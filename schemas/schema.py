from pydantic import BaseModel, Field, ConfigDict


class Content(BaseModel):
    date: str = Field(description="안건 관련 날짜 또는 마감일")
    content: str = Field(description="안건 또는 결정 내용")
    manager: str = Field(description="담당자 (없으면 빈 문자열)", default="")

    model_config = ConfigDict(from_attributes=True)

class MinutesSchema(BaseModel):
    date: str = Field(description="회의 날짜")
    title: str = Field(description="회의 제목")
    attendee: list[str] = Field(description="회의 참여자 목록")
    content: list[Content] = Field(
        description="회의 안건 및 결정 사항 목록"
    )

    model_config = ConfigDict(from_attributes=True)
