class ActionError(Exception):
    def __init__(self, status, error, detail):
        self.status = status
        self.error = error
        self.detail = detail


def condition(message):
    raise ActionError(422, "condition_failed", message)


class State:
    actions = {}

    def execute(self, layout, action, role, body):
        if action not in self.actions:
            raise ActionError(409, "invalid_action", "Действие недоступно в текущем состоянии")
        if self.actions[action] != role:
            raise ActionError(403, "forbidden", "Недостаточно прав")
        allowed_fields = {
            "submit": {"layout_url"},
            "legal_review": {"result"},
            "brand_review": {"result"},
        }.get(action, set())
        if body.model_fields_set - allowed_fields - {"comment"}:
            condition("Лишние поля для данного действия")
        getattr(self, action)(layout, body)


class Draft(State):
    actions = {"assign": "marketer"}

    def assign(self, layout, body):
        layout.status = "designing"


class Designing(State):
    actions = {"submit": "designer", "expire": "system"}

    def submit(self, layout, body):
        if not body.layout_url:
            condition("Укажите ссылку на макет")
        layout.layout_url = body.layout_url
        layout.legal_result = None
        layout.brand_result = None
        layout.status = "reviewing"

    def expire(self, layout, body):
        layout.status = "expired"


class Reviewing(State):
    actions = {
        "legal_review": "lawyer",
        "brand_review": "brand_manager",
        "evaluate": "system",
    }

    def legal_review(self, layout, body):
        if layout.legal_result is not None or body.result is None:
            condition("Нужен результат ещё не завершённой юридической проверки")
        layout.legal_result = body.result

    def brand_review(self, layout, body):
        if layout.brand_result is not None or body.result is None:
            condition("Нужен результат ещё не завершённой проверки бренда")
        layout.brand_result = body.result

    def evaluate(self, layout, body):
        results = (layout.legal_result, layout.brand_result)
        if None in results:
            condition("Не завершены обе проверки")
        if "reject" in results:
            layout.status = "rejected"
        elif "revise" in results:
            layout.status = "designing"
        else:
            layout.status = "ready"


class Ready(State):
    actions = {"approve": "marketer", "expire": "system"}

    def approve(self, layout, body):
        layout.status = "approved"

    def expire(self, layout, body):
        layout.status = "expired"


class Approved(State):
    pass


class Rejected(State):
    pass


class Expired(State):
    pass


states = {
    "draft": Draft,
    "designing": Designing,
    "reviewing": Reviewing,
    "ready": Ready,
    "approved": Approved,
    "rejected": Rejected,
    "expired": Expired,
}
