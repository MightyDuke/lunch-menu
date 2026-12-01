from pydantic import BaseModel, RootModel
from lunch_menu.models.menu import MenuForEstablishmentResponse

class EstablishmentEntryResponse(BaseModel):
    name: str
    homepage: str
    linkOnly: bool

class EstablishmentEntriesResponse(RootModel):
    root: dict[str, EstablishmentEntryResponse]
    
    model_config = {
        "json_schema_extra": {
            "examples": [{
                "bo-asi": {
                    "name": "Bo Asi!",
                    "homepage": "https://www.boasi.cz",
                    "linkOnly": False
                }, 
                "hodonanka":{
                    "name": "Hodoňanka", 
                    "homepage": "https://www.rozvoz-jidla-ostrava.cz", 
                    "linkOnly": False
                }
            }]
        }
    }

class MenuForAllEstablishmentsItemResponse(EstablishmentEntryResponse):
    menu: MenuForEstablishmentResponse | None

class MenuForAllEstablishmentsResponse(RootModel):
    root: dict[str, MenuForAllEstablishmentsItemResponse]