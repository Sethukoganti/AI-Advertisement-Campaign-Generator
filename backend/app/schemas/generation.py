from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field, model_validator


ToneType = Literal["professional", "emotional", "humorous", "persuasive"]


class Persona(BaseModel):
    name: str
    age_range: str
    occupation: str
    pain_points: List[str] = Field(min_length=1)
    motivations: List[str] = Field(min_length=1)
    preferred_channels: List[str] = Field(min_length=1)


class ChannelRecommendation(BaseModel):
    channel: str
    priority: Literal["primary", "secondary", "experimental"]
    rationale: str
    recommended_format: str


class StrategyOutput(BaseModel):
    positioning: str
    personas: List[Persona] = Field(min_length=2, max_length=3)
    persona_strategies: Dict[str, str]
    channels: List[ChannelRecommendation] = Field(min_length=2)
    promotional_strategies: List[str] = Field(default_factory=list, min_length=3)
    creator_recommendations: List["CreatorRecommendation"] = Field(default_factory=list)


class CreatorRecommendation(BaseModel):
    creator_type: str
    platform: str
    audience_fit: str
    discovery_query: str
    collaboration_brief: str
    success_metric: str


class VariationAngle(BaseModel):
    angle_name: str
    hook: str
    headline: str
    body: str
    cta: str


class DescriptionsOutput(BaseModel):
    short: str
    medium: str
    long: str
    promotional: str


class SocialPost(BaseModel):
    id: str
    platform: Literal["Instagram", "Facebook", "LinkedIn", "X"]
    caption: str
    hashtags: List[str]
    cta: str

    @model_validator(mode="after")
    def enforce_platform_character_limit(self) -> "SocialPost":
        limits = {"Instagram": 2200, "Facebook": 63206, "LinkedIn": 3000, "X": 280}
        hashtags = " ".join(self.hashtags)
        content = f"{self.caption}\n\n{hashtags}\n{self.cta}"
        if len(content) > limits[self.platform]:
            raise ValueError(f"{self.platform} post exceeds its {limits[self.platform]} character limit")
        return self


class EmailDraft(BaseModel):
    subject_lines: List[str] = Field(min_length=3)
    preview_text: str
    plain_text: str
    html_body: str


class WhatsAppDraft(BaseModel):
    id: str
    label: str
    message: str


class VideoScene(BaseModel):
    scene_number: int
    duration_seconds: int = Field(ge=1)
    visual: str
    voiceover: str
    on_screen_text: str


class VideoScript(BaseModel):
    duration_target: Literal[15, 30, 60]
    title: str
    hook: str
    scenes: List[VideoScene] = Field(min_length=2)
    generation_prompt: str = ""
    audio_direction: str = ""

    @model_validator(mode="after")
    def enforce_target_duration(self) -> "VideoScript":
        total_seconds = sum(scene.duration_seconds for scene in self.scenes)
        if total_seconds != self.duration_target:
            raise ValueError(
                f"Scene durations total {total_seconds}s; expected {self.duration_target}s"
            )
        return self


class VisualConcept(BaseModel):
    title: str
    mood: str
    composition: str
    color_direction: str


class CopyOutput(BaseModel):
    slogans: List[str] = Field(min_length=10)
    favorite_slogans: List[str] = Field(default_factory=list)
    descriptions: DescriptionsOutput
    variations: List[VariationAngle] = Field(min_length=3)
    social_posts: List[SocialPost] = Field(min_length=4)
    email: EmailDraft
    whatsapp_drafts: List[WhatsAppDraft] = Field(min_length=2)
    video_scripts: List[VideoScript] = Field(min_length=3)
    visual_concepts: List[VisualConcept] = Field(min_length=3)

    @model_validator(mode="after")
    def include_all_platforms_and_video_lengths(self) -> "CopyOutput":
        platforms = {post.platform for post in self.social_posts}
        required_platforms = {"Instagram", "Facebook", "LinkedIn", "X"}
        missing_platforms = required_platforms - platforms
        if missing_platforms:
            raise ValueError(f"Missing social platform drafts: {', '.join(sorted(missing_platforms))}")

        durations = {script.duration_target for script in self.video_scripts}
        missing_durations = {15, 30, 60} - durations
        if missing_durations:
            raise ValueError(
                f"Missing video script durations: {', '.join(str(value) for value in sorted(missing_durations))}s"
            )
        return self


class ReportSummaryOutput(BaseModel):
    executive_summary: str
    kpis: List[str] = Field(min_length=3)
    risks_and_mitigations: List[str] = Field(min_length=2)


class ClaimFlag(BaseModel):
    location: str
    phrase: str
    reason: str


class JobStepState(BaseModel):
    name: str
    status: Literal["pending", "running", "completed", "failed"] = "pending"
    progress_pct: int = 0
    error_message: Optional[str] = None


class GenerationJobResponse(BaseModel):
    id: str
    campaign_id: str
    status: Literal["queued", "running", "completed", "failed"]
    current_step: Optional[str] = None
    steps: List[JobStepState]
    created_at: datetime
    updated_at: datetime
