from asyncio import TaskGroup
from typing import Annotated
from fastapi import Depends
from fastapi_mcp_router import MCPRouter
from lunch_menu.models.establishments import MenuForAllEstablishmentsResponse
from lunch_menu.services.lunch_menu import LunchMenuService

async def accept_all(*args, **kwargs) -> bool:
    return True

router = MCPRouter(auth_validator = accept_all)

@router.tool(    
    name = "Get menus for all establishments",
    description = 
        "Get lunch menus for all available establishments and for the whole week. "
        "The `name` property represents the pretty name of the establishment and should be prefered. "
        "The `menu` property is always null for establishments where `linkOnly` is true. "
        "If the `linkOnly` property is false and the menu is null, it means an error has occured."
)
async def get_menus_for_all_establishments(lunch_menu: Annotated[LunchMenuService, Depends()]) -> MenuForAllEstablishmentsResponse:
    establishments = await lunch_menu.get_establishments()

    async def get_menu_task(establishment: str):
        if establishments[establishment]["linkOnly"]:
            return None

        try:
            return await lunch_menu.get_menu(establishment)
        except:
            return None

    async with TaskGroup() as task_group:
        tasks = {
            establishment: task_group.create_task(get_menu_task(establishment))
            for establishment 
            in establishments.keys()
        }

    return {
        establishment: { **info, "menu": tasks[establishment].result()}
        for establishment, info
        in establishments.items()
    }
