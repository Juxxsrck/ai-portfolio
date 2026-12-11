from pydantic import BaseModel, Field


class Chunk(BaseModel):
    id: int
    doc: str
    page: int  # 1-based
    text: str


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


# --- what the LLM must return -------------------------------------------------
class LLMCitation(BaseModel):
    source_id: int = Field(description="The [id] of the source passage")
    quote: str = Field(description="Short verbatim excerpt (max ~25 words) copied exactly from that passage")


class LLMAnswer(BaseModel):
    answerable: bool = Field(description="false if the sources do not contain the answer")
    answer: str = Field(description="Answer in the user's language, or a short 'not found' message")
    citations: list[LLMCitation]


# --- what the API returns -----------------------------------------------------
class Citation(BaseModel):
    doc: str
    page: int
    quote: str
    verified: bool = Field(description="quote was found verbatim in the cited page")


class Answer(BaseModel):
    answerable: bool
    answer: str
    citations: list[Citation]
    retrieved: list[dict]  # doc/page/score of the passages given to the model (for transparency)
