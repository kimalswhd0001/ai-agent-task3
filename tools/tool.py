from langchain_core.tools import tool
from database.connection import SessionLocal
from schemas.schema import MinutesSchema
from models.model import MinutesModel


@tool
def save(data: MinutesSchema):
    """분석 완료된 회의록을 데이터베이스에 저장한다.
    회의날짜와 회의제목이 같은 데이터베이스는 거부된다."""
    with SessionLocal() as db:
        if (
            db.query(MinutesModel)
            .filter(MinutesModel.date == data.date, MinutesModel.title == data.title)
            .first()
        ):
            return "회의 날짜와 회의 제목이 모두 중복된 값이 존재합니다."
        m = MinutesModel(**data.model_dump())
        db.add(m)
        db.commit()
        db.refresh(m)

    return f"저장되었습니다: {data.model_dump()}"


@tool
def search(date: str | None = None, title: str | None = None):
    """저장된 데이터베이스에서 회의 날짜 혹은 회의 제목을 검색하여 회신한다.
    둘 다 넣으면 둘 다 일치, 하나만 넣으면 그 값으로 검색, 빈값이 입력되었으면, 모든 저장된 회의록을 반환한다."""
    with SessionLocal() as db:
        if date and title:
            target = (
                db.query(MinutesModel)
                .filter((MinutesModel.title == title), (MinutesModel.date == date))
                .all()
            )
            if not target:
                return "저장된 정보가 없습니다."
            return [MinutesSchema.model_validate(t) for t in target]
        elif date or title:
            target = (
                db.query(MinutesModel)
                .filter((MinutesModel.title == title) | (MinutesModel.date == date))
                .all()
            )
            if not target:
                return "저장된 정보가 없습니다."
            return [MinutesSchema.model_validate(t) for t in target]
        else:
            target = db.query(MinutesModel).all()
            return [MinutesSchema.model_validate(t) for t in target]


@tool
def fix(date: str, title: str, data: MinutesSchema):
    """입력된 회의 날짜와 회의 제목을 바탕으로 회의록을 검색하고, 세부 수정사항을 반영한다."""
    with SessionLocal() as db:
        target = (
            db.query(MinutesModel)
            .filter(MinutesModel.date == date, MinutesModel.title == title)
            .update(data.model_dump())
        )
        if target == 0:
            return "해당 날짜와 제목의 회의록을 찾을 수 없습니다."
        db.commit()
        return f"수정했습니다: {data.model_dump()}"


@tool
def delete(date: str, title: str):
    """입력된 회의 날짜와 회의 제목을 바탕으로 회의록을 검색하고, 삭제한다."""
    with SessionLocal() as db:
        target = (
            db.query(MinutesModel)
            .filter(MinutesModel.date == date, MinutesModel.title == title)
            .first()
        )
        if not target:
            return "해당 날짜와 제목의 회의록을 찾을 수 없습니다."
        db.delete(target)
        db.commit()
        return "삭제했습니다."
