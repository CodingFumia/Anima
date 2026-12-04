from pydantic import BaseModel, model_validator


class ExpressionConfig(BaseModel):
    image: str
    description: str


class CharacterConfig(BaseModel):
    id: str
    name: str
    description: str

    personality: list[str]
    behavior: list[str]

    default_expression: str
    expressions: dict[str, ExpressionConfig]

    @model_validator(mode="after")
    def validate_default_expression(self):
        if self.default_expression not in self.expressions:
            raise ValueError(
                "Default expression must exist in expressions."
            )

        return self


class CharacterResponse(BaseModel):
    id: str
    name: str
    description: str
    default_expression: str
    expressions: dict[str, ExpressionConfig]