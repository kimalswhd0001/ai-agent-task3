"""
오늘의 할일 - 회의록 CRUD 만들기
tool : 저장, 검색, 수정, 삭제
pydantic 활용
Human-in-the-Loop : 저장, 수정, 삭제 시 승인 처리

--------
예)

12/1 주간회의, 김팀장 이대리 박사원
신규 앱 출시 12/20로 확정. 로그인 버그는 이대리가 12/5까지 수정.
마케팅 배너는 박사원이 시안 2개 금요일까지. 다음 회의 12/8

회의록 저장해줘 -> hitl(승인 대기) -> 승인 후 tool 동작 -> mysql 저장 (편집됨)

-------
회의 날짜랑 회의 제목을 유니크 값으로 설정해서 진행
edit 에서 수정 값을 입력 하면 문자열로 저장되서, ast.literal_eval 을 사용해서 파이썬 값을 적은 문자열을 실제 파이썬 값으로 바꿈.
다만 문자열을 입력 받은 항목마저 해당 함수를 쓰면 오류가 발생하기 때문에 지정한 값에만 적용하도록 설정

입력할땐, 한문장으로 입력 필요

"""


import ast
from datetime import date

from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from core.llm import get_llm
from database.connection import Base, engine
from models.model import MinutesModel
from tools.tool import save, search, fix, delete
from langchain.agents.middleware import HumanInTheLoopMiddleware

Base.metadata.create_all(bind=engine)


SYSTEM_PROMPT = """너는 회의록 정리 비서다. 오늘은 {today}이다.
    - 사용자가 회의 메모를 주면 날짜, 제목, 참석자, 안건(날짜/내용/담당자)으로 정리해 save 로 저장한다.
    - 날짜는 반드시 YYYY-MM-DD로 바꾼다. '금요일까지' 같은 표현도 오늘 기준으로 계산한다.
    - 조회 요청은 search 를 사용한다. 날짜(date)와 제목(title)은 따로 넣고, 모르면 비워 둔다.
    - 수정 요청은 search 로 기존 회의록을 확인한 뒤, 수정 후 전체 회의록을 fix 에 넣어 호출한다.
      단, 이 대화에서 이미 저장/조회한 회의록이면 그 날짜와 제목을 그대로 사용한다.
    - 삭제 요청은 회의 날짜와 제목을 확인한 뒤 delete 를 호출한다.
    - 도구 실행이 거절되면 거절 사유를 반영해 사용자에게 필요한 정보를 질문한다.
    - 답변은 한국어로 짧게 한다."""


def build_agent():
    return create_agent(
        model=get_llm(),
        tools=[save, search, fix, delete],
        system_prompt=SYSTEM_PROMPT.format(today=date.today()),
        checkpointer=InMemorySaver(),
        middleware=[
            HumanInTheLoopMiddleware(
                interrupt_on={
                    "save": {"allowed_decisions": ["approve", "edit", "reject"]},
                    "fix": {"allowed_decisions": ["approve", "edit", "reject"]},
                    "delete": {"allowed_decisions": ["approve", "edit", "reject"]},
                },
                description_prefix="도구 실행 승인이 필요합니다",
            )
        ],
    )


def main():
    agent = build_agent()
    config = {"configurable": {"thread_id": "minutes-console"}}

    print("회의록 비서입니다. 종료하려면 q 를 입력하세요.")
    while True:
        user_input = input("사용자: ").strip()
        if user_input == "q":
            break

        result = agent.invoke(
            {"messages": [{"role": "user", "content": user_input}]},
            config,
        )

        while "__interrupt__" in result:
            print("일시 정지. 도구 실행 전")
            t = result["__interrupt__"]
            print("--승인 요청--")
            decisions = []
            for action, review in zip(
                t[0].value["action_requests"], t[0].value["review_configs"]
            ):
                print(f"도구 : {action["name"]}")
                print(f"인자 : ")
                args = (
                    action["args"]
                    if action["name"] == "delete"
                    else action["args"]["data"]
                )
                for k, v in args.items():
                    print(f"{k} : {v}")
                answer = input(f"실행할까요? {review["allowed_decisions"]} : ").strip()
                if answer == "approve":
                    decisions.append({"type": "approve"})
                elif answer == "edit":
                    key = input(f"고칠 항목 ( {list(args.keys())} ) key 입력 : ").strip()
                    while key not in args:
                        print(f"'{key}' 은(는) 없는 항목입니다.")
                        key = input(f"고칠 항목 ( {list(args.keys())} ) key 입력 : ").strip()
                    print(f"기존 {key} 값 : {args[key]}")
                    value = input(f"새 {key} 값 입력 : ").strip()


                    # 리스트 필드는 문자열을 실제 리스트로 변환 (형식이 틀리면 다시 입력)
                    if key in ("attendee", "content"):
                        while True:
                            try:
                                value = ast.literal_eval(value)
                                if isinstance(value, list):
                                    break
                                print("[ ] 로 감싼 리스트 형식으로 입력하세요.")
                            except (ValueError, SyntaxError):
                                print("형식이 올바르지 않습니다. 기존 값을 복사해서 고쳐 입력하세요.")
                            value = input(f"새 {key} 값 입력 : ").strip()



                    new_args = (
                        {**args, key: value}
                        if action["name"] == "delete"
                        else {**action["args"], "data": {**args, key: value}}
                    )
                    decisions.append(
                        {
                            "type": "edit",
                            "edited_action": {"name": action["name"], "args": new_args},
                        }
                    )
                else:
                    decisions.append(
                        {"type": "reject", "message": "사용자가 실행 취소"}
                    )

            result = agent.invoke(Command(resume={"decisions": decisions}), config)

        print("--- 최종 답변 ---")
        print(result["messages"][-1].content)


if __name__ == "__main__":
    main()
