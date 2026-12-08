"""Pydantic models for the CareerMatch AI API."""

from pydantic import BaseModel, ConfigDict, Field


class RootResponse(BaseModel):
    """Public description of the service."""

    service: str
    message: str
    health: str
    analyze: str


class HealthResponse(BaseModel):
    """Liveness payload for the API process."""

    status: str
    service: str


class AnalysisResponse(BaseModel):
    """Heuristic comparison of a resume and a job description.

    Scores are indicators of textual and catalog overlap. They are not hiring
    probabilities and they do not prove competence.
    """

    model_config = ConfigDict(extra="forbid")

    overall_score: float = Field(
        ge=0,
        le=100,
        description="Sezgisel genel skor (0-100). İşe alım olasılığı değildir.",
    )
    textual_similarity: float = Field(
        ge=0,
        le=100,
        description="TF-IDF kosinüs benzerliğinin 0-100 ölçeğine çevrilmiş hali.",
    )
    skill_match_score: float | None = Field(
        default=None,
        ge=0,
        le=100,
        description=(
            "Eşleşen ilan becerisi / tespit edilen ilan becerisi × 100. "
            "İlanda beceri yoksa null."
        ),
    )
    matched_skills: list[str]
    missing_skills: list[str]
    additional_skills: list[str]
    resume_skills: list[str]
    job_skills: list[str]
    recommendations: list[str]
    warnings: list[str]
    company: str | None = None
    position: str | None = None


class SkillFrequency(BaseModel):
    """How often a catalog skill was detected. This is not proficiency."""

    model_config = ConfigDict(extra="forbid")

    skill: str
    category: str
    count: int = Field(ge=0)


class SkillCategoryInsight(BaseModel):
    """Catalog skills grouped by their stored category."""

    model_config = ConfigDict(extra="forbid")

    category: str
    skills: list[str]


class SectionInsight(BaseModel):
    """Whether a standard heading was explicitly present."""

    model_config = ConfigDict(extra="forbid")

    detected: bool
    heading: str | None = None


class EducationInsight(BaseModel):
    """Degree labels copied only from explicit phrases."""

    model_config = ConfigDict(extra="forbid")

    section_detected: bool
    explicit_levels: list[str]
    highest_level: str | None = None


class ExperienceInsight(BaseModel):
    """Experience claims limited to numbered experience phrases."""

    model_config = ConfigDict(extra="forbid")

    section_detected: bool
    explicit_phrases: list[str]
    years: int | None = None


class ContactPresence(BaseModel):
    """Contact patterns are reported as booleans, never as raw values."""

    model_config = ConfigDict(extra="forbid")

    email_present: bool
    phone_present: bool
    linkedin_present: bool


class ReadabilityInsight(BaseModel):
    """Aggregate text-shape indicators without the source text."""

    model_config = ConfigDict(extra="forbid")

    character_count: int
    word_count: int
    line_count: int
    letter_ratio: float
    special_character_ratio: float
    long_line_count: int


class CompletenessInsight(BaseModel):
    """Heading coverage. A missing heading is not proof the fact is absent."""

    model_config = ConfigDict(extra="forbid")

    present_sections: list[str]
    missing_sections: list[str]


class AtsCheck(BaseModel):
    """One transparent formatting check."""

    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    passed: bool
    detail: str


class AtsReport(BaseModel):
    """Heuristic formatting report. Not an ATS certification."""

    model_config = ConfigDict(extra="forbid")

    disclaimer: str
    formatting_score: float = Field(ge=0, le=100)
    checks: list[AtsCheck]
    passed_checks: list[str]
    warnings: list[str]
    suggestions: list[str]


class ResumeAnalysisResponse(BaseModel):
    """Standalone resume profile. Raw resume text is intentionally absent."""

    model_config = ConfigDict(extra="forbid")

    method: str
    page_count: int | None = None
    sections: dict[str, SectionInsight]
    education: EducationInsight
    experience: ExperienceInsight
    technical_skills: list[str]
    skill_categories: list[SkillCategoryInsight]
    skill_frequencies: list[SkillFrequency]
    projects_detected: bool
    certifications_detected: bool
    explicit_certifications: list[str]
    languages_detected: bool
    contact: ContactPresence
    readability: ReadabilityInsight
    completeness: CompletenessInsight
    recommendations: list[str]
    warnings: list[str]
    ats: AtsReport


class LearningItem(BaseModel):
    """One rule-based study step. It is not an external course."""

    model_config = ConfigDict(extra="forbid")

    sequence: int = Field(ge=1)
    topic: str
    reason: str
    objectives: list[str]
    activities: list[str]
    portfolio_project: str
    method: str


class JobMatchResponse(BaseModel):
    """Compatible overlap analysis plus explicit requirement classification."""

    model_config = ConfigDict(extra="forbid")

    analysis: AnalysisResponse
    semantic_similarity: float | None = Field(default=None, ge=0, le=100)
    similarity_method: str
    semantic_warning: str | None = None
    skill_categories: list[SkillCategoryInsight]
    required_skills: list[str]
    preferred_skills: list[str]
    experience_requirements: list[str]
    education_requirements: list[str]
    certification_requirements: list[str]
    matched_requirements: list[str]
    undetected_requirements: list[str]
    uncertain_requirements: list[str]
    learning_plan: list[LearningItem]
    method_notes: list[str]


class RankedJobMatch(BaseModel):
    """A job match placed by overall overlap score."""

    model_config = ConfigDict(extra="forbid")

    rank: int = Field(ge=1)
    match: JobMatchResponse


class UndetectedSkillFrequency(BaseModel):
    """How many compared jobs marked a skill as an undetected requirement."""

    model_config = ConfigDict(extra="forbid")

    skill: str
    count: int = Field(ge=1)


class ComparisonMetrics(BaseModel):
    """Summary numbers for a small job batch."""

    model_config = ConfigDict(extra="forbid")

    job_count: int = Field(ge=2, le=5)
    best_overall_score: float
    lowest_overall_score: float
    score_spread: float


class ComparisonResponse(BaseModel):
    """Ranked comparison of one resume against several job descriptions."""

    model_config = ConfigDict(extra="forbid")

    results: list[RankedJobMatch]
    common_requested_skills: list[str]
    frequent_undetected_skills: list[UndetectedSkillFrequency]
    metrics: ComparisonMetrics
    development_priorities: list[LearningItem]
    notes: list[str]


class InterviewQuestion(BaseModel):
    """One curated interview prompt."""

    model_config = ConfigDict(extra="forbid")

    id: str
    category: str
    difficulty: str
    type: str
    prompt: str
    expected_topics: list[str]


class InterviewRequest(BaseModel):
    """Filters for the local question bank."""

    model_config = ConfigDict(extra="forbid")

    position: str | None = Field(default=None, max_length=120)
    skills: list[str] = Field(default_factory=list, max_length=40)
    difficulty: str = Field(default="all", pattern="^(easy|medium|hard|all)$")
    limit: int = Field(default=8, ge=1, le=20)


class InterviewResponse(BaseModel):
    """Template-selected questions. Not a model-generated interview."""

    model_config = ConfigDict(extra="forbid")

    method: str
    position: str | None = None
    skills: list[str]
    difficulty: str
    matched_categories: list[str]
    questions: list[InterviewQuestion]
    warning: str | None = None
