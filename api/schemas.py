from pydantic import BaseModel, Field,ConfigDict

class TaskCreate(BaseModel):
    model_config = ConfigDict(strict=True)

    title:str = Field(...,min_length=1,max_length=100)
    description:str | None =  Field(default= None, min_length=0,max_length=255)
    is_completed: bool = Field(default=False)

class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=255)
    is_completed: bool | None = None

class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    is_completed: bool