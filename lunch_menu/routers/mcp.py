from asyncio import TaskGroup
from typing import Annotated
from fastapi import Depends, Request
from fastapi_mcp_router import MCPRouter
from lunch_menu.models.establishments import MenuForAllEstablishmentsResponse
from lunch_menu.models.voting import VoteResponse
from lunch_menu.services.lunch_menu import LunchMenuService
from lunch_menu.services.voting import VotingService

async def accept_all(request: Request, api_key: str | None, bearer_token: str | None) -> bool:
    return True

router = MCPRouter(auth_validator = accept_all)

@router.tool(    
    title = "Get menus",
    description = 
        "Get lunch menus for all available establishments and for the whole week. "
        "The `name` property represents the pretty name of the establishment and should be prefered. "
        "All dates are in the ISO format. "
        "If the date property is `week` that means the menu items are for the whole week. "
        "The `linkOnly` property means the menu isn't available via this tool. "
        "The `menu` property is always null for establishments where `linkOnly` is true. "
        "If the `linkOnly` property is false and the menu is null, it means an error has occured "
        "when retrieving the menu for the given establishment."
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
        menu_tasks = {
            establishment: task_group.create_task(get_menu_task(establishment))
            for establishment 
            in establishments.keys()
        }

    return {
        establishment: { **info, "menu": menu_tasks[establishment].result()}
        for establishment, info
        in establishments.items()
    }

@router.tool(
    title = "Get votes",
    description = 
        "The website allows people to vote for establishments. This tool returns "
        "all voting data, read-only. Only use this tool if the user asks for voting data. "
)
async def get_votes(voting_service: Annotated[VotingService, Depends()]) -> VoteResponse:
    votes = await voting_service.get_votes()
    return votes