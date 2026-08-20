from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class GeneratedImages(BaseModel):
    request_id: Optional[Union[int, float]]=None
    user_id: Optional[Union[int, float]]=None
    slot_index: int
    image_url: str
    format: str
    created_at_dt: Optional[Any]=None


class ReadGeneratedImages(BaseModel):
    request_id: Optional[Union[int, float]]=None
    user_id: Optional[Union[int, float]]=None
    slot_index: int
    image_url: str
    format: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class GenerationRequests(BaseModel):
    user_id: Optional[Union[int, float]]=None
    mode: str
    prompt: str
    style: str
    source_image_url: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadGenerationRequests(BaseModel):
    user_id: Optional[Union[int, float]]=None
    mode: str
    prompt: str
    style: str
    source_image_url: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostGenerationRequests(BaseModel):
    user_id: Optional[Union[int, float]]=None
    mode: str = Field(..., max_length=20)
    prompt: str = Field(..., max_length=9999)
    style: str = Field(..., max_length=20)
    source_image_url: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostGeneratedImages(BaseModel):
    request_id: Optional[Union[int, float]]=None
    user_id: Optional[Union[int, float]]=None
    slot_index: Union[int, float] = Field(...)
    image_url: str = Field(..., max_length=100)
    format: str = Field(..., max_length=10)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutGenerationRequestsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    mode: str = Field(..., max_length=20)
    prompt: str = Field(..., max_length=9999)
    style: str = Field(..., max_length=20)
    source_image_url: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutGeneratedImagesId(BaseModel):
    id: str = Field(..., max_length=100)
    request_id: Optional[Union[int, float]]=None
    user_id: Optional[Union[int, float]]=None
    slot_index: Union[int, float] = Field(...)
    image_url: str = Field(..., max_length=100)
    format: str = Field(..., max_length=10)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetGenerationRequestsIdQueryParams(BaseModel):
    """Query parameter validation for get_generation_requests_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetGeneratedImagesIdQueryParams(BaseModel):
    """Query parameter validation for get_generated_images_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteGenerationRequestsIdQueryParams(BaseModel):
    """Query parameter validation for delete_generation_requests_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteGeneratedImagesIdQueryParams(BaseModel):
    """Query parameter validation for delete_generated_images_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
