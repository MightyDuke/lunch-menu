from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException
from lunch_menu.models.establishments import EstablishmentEntriesResponse
from lunch_menu.models.menu import MenuForEstablishmentResponse
from lunch_menu.services.lunch_menu import LunchMenuService

router = APIRouter(tags = ["Menu"])

@router.get("/establishments", name = "Get Establishments", description = "Get all available establishments")
async def establishments(lunch_menu: Annotated[LunchMenuService, Depends()]) -> EstablishmentEntriesResponse:
    establishments = await lunch_menu.get_establishments()
    return EstablishmentEntriesResponse(establishments)

@router.get("/establishments/{establishment}", name = "Get Menu", description = "Get the menu for the given establishment")
async def establishment(establishment: str, lunch_menu: Annotated[LunchMenuService, Depends()]) -> MenuForEstablishmentResponse:
    try:
        menu = await lunch_menu.get_menu(establishment)
    except ValueError as error:
        raise HTTPException(404, str(error))
    except NotImplementedError as error:
        raise HTTPException(400, str(error))

    return MenuForEstablishmentResponse(menu)
