from asyncio import TaskGroup
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException
from lunch_menu.models.establishments import EstablishmentEntriesResponse, MenuForAllEstablishmentsResponse
from lunch_menu.models.menu import MenuForEstablishmentResponse
from lunch_menu.services.lunch_menu import LunchMenuService

router = APIRouter(tags = ["Menu"])

@router.get(
    "/establishments", 
    name = "Get Establishments", 
    description = 
        "Return all available establishments. "
        "The keys of the dictionary returned signify an establishment. It can be used as "
        "a parameter in the `get_menu_for_establishment` operation."
        "Link only menu means that the given establishment doesn't provide a menu and "
        "no attempt should be made to get a menu.",
    operation_id = "get_available_establishments"
)
async def establishments(lunch_menu: Annotated[LunchMenuService, Depends()]) -> EstablishmentEntriesResponse:
    establishments = await lunch_menu.get_establishments()
    return EstablishmentEntriesResponse(establishments)

@router.get(
    "/establishments/all",
    name = "Get All Menus",
    description = 
        "Get menus for all available establishments and for the whole week."
        "Prefer this if asking for multiple menus, for example "
        "if you want to know menus for the entire day."
        "Otherwise, follow the same rules as for the `get_menu_for_establishment` operation. "
        "The menu returned is always null for establishments where `linkOnly` is true. "
        "If it's false and the menu is null, it means an error has occured.",
    operation_id = "get_menus_for_all_establishments"
)
async def all_establishments(lunch_menu: Annotated[LunchMenuService, Depends()]) -> MenuForAllEstablishmentsResponse:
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

@router.get(
    "/establishments/{establishment}", 
    name = "Get Menu", 
    description = 
        "Get the menu for the given establishment. Use the dictionary key acquired from "
        "`get_available_establishments` as a paramater. If the user asks for a specific day, "
        "make sure to also include the weekly menu. Weekly menu has `week` as the key.",
    operation_id = "get_menu_for_establishment",
    responses = {
        404: {
            "description": "Establishment doesn't exist",
            "model": str,
        },
        400: {
            "description": "Establishment doesn't provide a menu",
            "model": str,
        }
    }
)
async def establishment(establishment: str, lunch_menu: Annotated[LunchMenuService, Depends()]) -> MenuForEstablishmentResponse:
    try:
        menu = await lunch_menu.get_menu(establishment)
    except ValueError as error:
        raise HTTPException(404, str(error))
    except NotImplementedError as error:
        raise HTTPException(400, str(error))

    return MenuForEstablishmentResponse(menu)
