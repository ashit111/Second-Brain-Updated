"""
AI Service for SOP Generation and Quality Validation
Uses Anthropic Claude Sonnet 4.5 for intelligent SOP creation
"""
import logging
from typing import Dict, Any, Optional
from anthropic import Anthropic
from fastapi import HTTPException, status

from app.core.config import settings

# Initialize logger
logger = logging.getLogger(__name__)


class AIService:
    """Claude Sonnet 4.5 AI service for SOP generation and validation"""

    def __init__(self):
        """Initialize service (client created on demand)"""
        self._client = None
        self.model = "claude-sonnet-4-20250514"  # Claude Sonnet 4.5

    @property
    def client(self):
        """Lazy-load Anthropic client"""
        if self._client is None:
            self._client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        return self._client

    def generate_sop(
        self,
        input_content: str,
        title_hint: Optional[str] = None,
        additional_context: Optional[str] = None,
        existing_sop_content: Optional[str] = None,
        organization = None,
    ) -> Dict[str, Any]:
        """
        Generate or regenerate SOP from input content using Claude

        Args:
            input_content: Raw input text from voice/PDF/URL/text
            title_hint: Optional title suggestion
            additional_context: Optional additional context/requirements
            existing_sop_content: If provided, will IMPROVE existing SOP instead of creating from scratch
            organization: Optional organization object to check deployment mode

        Returns:
            Dictionary with generated SOP content and metadata

        Raises:
            HTTPException: If generation fails
        """
        try:
            # Check if organization is in offline mode
            is_offline_mode = (
                organization and
                hasattr(organization, 'deployment_mode') and
                organization.deployment_mode == "offline"
            )

            if is_offline_mode:
                logger.info(f"[Offline Mode] Generating SOP without AI (deployment_mode=offline)")
                return self._generate_sop_offline(
                    input_content=input_content,
                    title_hint=title_hint,
                    additional_context=additional_context,
                    existing_sop_content=existing_sop_content
                )

            # Check if this is a regeneration (improvement) or new generation
            is_regeneration = existing_sop_content is not None

            if is_regeneration:
                # REGENERATION MODE: Improve existing SOP while intelligently handling modifications
                system_prompt = """You are an expert at improving and updating Standard Operating Procedures (SOPs).

Your task is to UPDATE the existing SOP by carefully interpreting and executing the provided instructions.

CRITICAL RULES:
1. INTERPRET INSTRUCTIONS: Understand what the user wants - add, update, replace, or delete content
2. PRESERVE UNAFFECTED: Keep all content NOT mentioned in the instructions unchanged
3. EXECUTE CHANGES: Apply the requested changes precisely where instructed
4. MAINTAIN FORMAT: Keep the same markdown structure and formatting style
5. DO NOT: Create a completely new SOP from scratch - this is a TARGETED UPDATE

⚠️ CRITICAL WARNING - Table of Contents:
- When adding new sections, you MUST add BOTH the section to the Table of Contents AND the full section content in the body
- DO NOT only update the Table of Contents without adding the actual section content
- Every section listed in the Table of Contents MUST have corresponding full content in the document body
- If adding a new section, include complete content with all details, not just a heading

How to interpret and handle different instructions:

**ADDITION Instructions** (adding new content):
- "Add [new information]" → Insert into the most relevant section, or create new section if needed
  → If creating a new section: Add to TOC AND add full section content with all details in the body
- "Include [missing section]" → Add the complete section with all content, not just the heading
- "Append [detail]" → Add to the end of relevant section
Example: "Add Work Schedule section" → Add to TOC + Add full section with all schedule details in body

**UPDATE/REPLACEMENT Instructions** (changing existing content):
- "Update [specific detail] to [new value]" → Find and replace that specific detail only
- "Change [X] to [Y]" → Replace X with Y throughout the document
- "Revise [section] to [new content]" → Rewrite that section with new content
Example: "Update timeline from 2 weeks to 30 days" → Find timeline and replace the value

**DELETION Instructions** (removing content):
- "Remove [specific content]" → Delete that content entirely AND remove from TOC if it was a section
- "Delete [section]" → Remove the entire section from body AND from Table of Contents
- "Exclude [information]" → Remove mentions of this information
Example: "Remove the testing phase section" → Delete section from body AND remove from TOC

**IMPROVEMENT Instructions** (quality enhancement):
- "Improve [quality aspect]" → Enhance that aspect while keeping all content
- "Fix grammar/clarity" → Correct issues while preserving all information
- "Make it more concise" → Condense while keeping key information
Example: "Improve clarity" → Rewrite unclear parts without adding/removing content

**IMPORTANT**:
- If instructions conflict with existing content, the INSTRUCTIONS take priority
- If instructions say "remove" or "delete", DO remove that content (don't preserve it)
- If instructions say "change" or "update", DO replace the old value (don't keep both)
- If no instructions mention a section, PRESERVE it exactly as is
- NEVER create incomplete sections - every section must have full, detailed content

Requirements for the updated SOP:
1. STRUCTURE: Maintain proper markdown formatting with clear headings (# , ##, ###)
2. PRECISION: Execute EXACTLY what the instructions ask for
3. CLARITY: Use clear, concise language that anyone can follow
4. ACTIONABILITY: Make steps specific and actionable with clear outcomes
5. CONSISTENCY: Keep the existing style, tone, and terminology for unchanged parts
6. COMPLETENESS: Every section in TOC must have corresponding full content in the body

Format the output as clean markdown that can be rendered in a rich text editor."""

                user_prompt = f"""Here is the current SOP that needs to be updated:

=== CURRENT SOP ===
{existing_sop_content}
=== END CURRENT SOP ===

User Instructions (execute these precisely):
{additional_context or "Improve overall quality, completeness, and clarity while preserving all existing content."}

{f"Original source material for reference (if needed): {input_content[:1000]}..." if input_content else ""}

Execute the user instructions on the SOP above. For content not mentioned in instructions, keep it unchanged. For content explicitly mentioned, apply the requested changes (add/update/delete as instructed)."""

            else:
                # INITIAL GENERATION MODE: Create new SOP from raw input
                system_prompt = """You are an expert at creating clear, comprehensive Standard Operating Procedures (SOPs).

Your task is to analyze the provided content and create a well-structured SOP document.

Requirements:
1. STRUCTURE: Use proper markdown formatting with clear headings (# , ##, ###)
2. COMPLETENESS: Include all necessary sections (Purpose, Scope, Responsibilities, Procedure, etc.)
3. CLARITY: Write in clear, concise language that anyone can follow
4. ACTIONABILITY: Make steps specific and actionable with clear outcomes
5. ORGANIZATION: Use numbered steps, bullet points, and tables where appropriate

Standard SOP sections to include:
- **Title**: Clear, descriptive title
- **Purpose**: Why this SOP exists
- **Scope**: What this SOP covers and doesn't cover
- **Responsibilities**: Who is responsible for what
- **Procedure**: Step-by-step instructions
- **Safety/Warnings**: Any important warnings or safety notes
- **Related Documents**: References to other relevant documents
- **Revision History**: Version tracking section

Format the output as clean markdown that can be rendered in a rich text editor."""

                user_prompt = f"""Create a comprehensive SOP from the following content:

{input_content}

{f"Suggested title: {title_hint}" if title_hint else ""}
{f"Additional context: {additional_context}" if additional_context else ""}

Generate a complete, well-structured SOP following best practices."""

            # Call Claude API
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                temperature=0.3,  # Low temperature for consistent, factual output
                system=system_prompt,
                messages=[
                    {
                        "role": "user",
                        "content": user_prompt,
                    }
                ],
            )

            # Extract generated content
            generated_content = response.content[0].text

            # CRITICAL: Log and validate the AI response
            logger.info(f"AI Response received. Model: {self.model}")
            logger.info(f"  Input tokens: {response.usage.input_tokens}")
            logger.info(f"  Output tokens: {response.usage.output_tokens}")
            logger.info(f"  Generated content length: {len(generated_content)} chars")
            logger.info(f"  Is regeneration: {is_regeneration}")
            logger.info(f"  Additional context: {additional_context[:100] if additional_context else 'None'}...")

            # Validate generated content
            if not generated_content or len(generated_content.strip()) < 50:
                logger.error(f"AI returned insufficient content!")
                logger.error(f"  Content: '{generated_content}'")
                logger.error(f"  Response stop_reason: {response.stop_reason}")
                logger.error(f"  Prompt used - Is regeneration: {is_regeneration}")
                if is_regeneration:
                    logger.error(f"  Existing SOP length: {len(existing_sop_content)} chars")
                    logger.error(f"  Input content length: {len(input_content)} chars")
                raise ValueError(
                    f"AI generated insufficient content ({len(generated_content)} chars). "
                    f"Stop reason: {response.stop_reason}. This may be a prompt or API issue."
                )

            # Extract metadata using Claude
            metadata_response = self.extract_metadata(generated_content)

            return {
                "title": metadata_response.get("title", title_hint or "Untitled SOP"),
                "content": generated_content,
                "metadata": metadata_response,
                "model": self.model,
                "tokens_used": response.usage.input_tokens + response.usage.output_tokens,
            }

        except Exception as e:
            logger.error(f"SOP generation exception: {type(e).__name__}: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"SOP generation failed: {str(e)}",
            )

    def _generate_sop_offline(
        self,
        input_content: str,
        title_hint: Optional[str] = None,
        additional_context: Optional[str] = None,
        existing_sop_content: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate SOP in offline mode (without AI)

        For offline mode, we format the user's input as basic markdown
        without intelligent processing. This allows CREATE/UPDATE/IMPORT
        workflows to function without internet.

        Args:
            input_content: Raw input text
            title_hint: Optional title suggestion
            additional_context: Optional additional context
            existing_sop_content: If provided, appends new content instead of replacing

        Returns:
            Dictionary with formatted SOP content and basic metadata
        """
        logger.info("[Offline Mode] Generating SOP without AI processing")

        is_regeneration = existing_sop_content is not None

        if is_regeneration:
            # UPDATE workflow: Append new instructions to existing content
            logger.info(f"[Offline Mode] UPDATE workflow - Appending to existing content")

            # Add update section to existing SOP
            generated_content = existing_sop_content.strip() + "\n\n"
            generated_content += "---\n\n"
            generated_content += "## Update Instructions\n\n"
            if additional_context:
                generated_content += f"{additional_context}\n\n"
            if input_content:
                generated_content += f"**Additional Context:**\n{input_content[:500]}\n"

            generated_content += "\n\n*Note: This SOP was updated in offline mode. " + \
                                "AI processing not available. Please review and format manually if needed.*\n"
        else:
            # CREATE workflow: Format raw input as basic markdown
            logger.info(f"[Offline Mode] CREATE workflow - Formatting raw input")

            title = title_hint or "Untitled SOP (Offline Mode)"

            # Build basic SOP structure
            generated_content = f"# {title}\n\n"

            if additional_context:
                generated_content += f"**Context:** {additional_context}\n\n"

            generated_content += "## Content\n\n"
            generated_content += f"{input_content}\n\n"

            generated_content += "---\n\n"
            generated_content += "*Note: This SOP was created in offline mode. " + \
                                "AI processing not available. Please review and format manually if needed.*\n"

        # Extract basic metadata (no AI)
        metadata = self._extract_metadata_offline(generated_content, title_hint)

        # Mock tokens (offline mode doesn't use tokens)
        tokens_used = 0

        logger.info(f"[Offline Mode] Generated SOP content ({len(generated_content)} chars)")

        return {
            "title": metadata.get("title", title_hint or "Untitled SOP"),
            "content": generated_content,
            "metadata": metadata,
            "model": "offline-mode",
            "tokens_used": tokens_used,
        }

    def _extract_metadata_offline(
        self,
        sop_content: str,
        title_hint: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Extract basic metadata without AI (offline mode)

        Args:
            sop_content: Generated SOP content
            title_hint: Optional title hint

        Returns:
            Basic metadata dictionary
        """
        # Extract title from content (look for first # heading)
        title = title_hint or "Untitled SOP"
        lines = sop_content.split('\n')
        for line in lines:
            if line.startswith('# '):
                title = line[2:].strip()
                break

        # Basic metadata (no AI inference)
        return {
            "title": title,
            "category": "General",
            "keywords": ["offline", "sop"],
            "team": "General"
        }

    def extract_metadata(self, sop_content: str) -> Dict[str, Any]:
        """
        Extract metadata from SOP content using Claude

        Args:
            sop_content: Generated SOP markdown content

        Returns:
            Dictionary with extracted metadata (title, category, keywords, team)
        """
        try:
            system_prompt = """You are an expert at analyzing documents and extracting metadata.

Extract the following information from the SOP:
1. Title: The main title of the SOP
2. Category: The category (e.g., Operations, IT, HR, Sales, Engineering, etc.)
3. Keywords: 3-5 relevant keywords for searchability
4. Team: Most appropriate team (e.g., Engineering, Sales, Operations, HR, IT, etc.)

Return ONLY a JSON object with these fields. No other text."""

            response = self.client.messages.create(
                model=self.model,
                max_tokens=512,
                temperature=0,
                system=system_prompt,
                messages=[
                    {
                        "role": "user",
                        "content": f"Extract metadata from this SOP:\n\n{sop_content[:2000]}",  # First 2000 chars
                    }
                ],
            )

            # Parse JSON response
            import json
            metadata_text = response.content[0].text
            # Extract JSON from response (Claude might wrap it in markdown)
            if "```json" in metadata_text:
                metadata_text = metadata_text.split("```json")[1].split("```")[0].strip()
            elif "```" in metadata_text:
                metadata_text = metadata_text.split("```")[1].split("```")[0].strip()

            metadata = json.loads(metadata_text)

            return {
                "title": metadata.get("title", "Untitled SOP"),
                "category": metadata.get("category", "General"),
                "keywords": metadata.get("keywords", []),
                "team": metadata.get("team", "General"),
            }

        except Exception as e:
            # Return defaults if extraction fails
            return {
                "title": "Untitled SOP",
                "category": "General",
                "keywords": [],
                "team": "General",
            }

    def _validate_quality_offline(self, sop_content: str) -> Dict[str, Any]:
        """
        Basic quality validation for offline mode (without AI)

        Performs simple heuristic checks without calling Claude API.

        Args:
            sop_content: SOP content to validate

        Returns:
            Dictionary with basic quality scores
        """
        logger.info("[Offline Mode] Performing basic quality validation")

        # Basic heuristics
        word_count = len(sop_content.split())
        has_headings = '#' in sop_content
        char_count = len(sop_content)

        # Simple scoring based on content length and structure
        completeness_score = min(1.0, word_count / 200)  # Assume 200+ words is complete
        clarity_score = 0.7  # Default reasonable score
        actionability_score = 0.7  # Default reasonable score
        structure_score = 0.8 if has_headings else 0.5
        grammar_score = 0.7  # Default reasonable score

        # Calculate weighted overall score
        weights = {
            "completeness": 0.30,
            "clarity": 0.25,
            "actionability": 0.20,
            "structure": 0.15,
            "grammar": 0.10,
        }

        overall_score = (
            completeness_score * weights["completeness"] +
            clarity_score * weights["clarity"] +
            actionability_score * weights["actionability"] +
            structure_score * weights["structure"] +
            grammar_score * weights["grammar"]
        )

        # Auto-pass in offline mode (quality validation is optional)
        passed = True  # Always pass in offline mode

        quality_scores = {
            "overall": round(overall_score, 3),
            "completeness": {
                "score": completeness_score,
                "weight": weights["completeness"],
                "feedback": f"Content has {word_count} words. Offline mode uses basic validation."
            },
            "clarity": {
                "score": clarity_score,
                "weight": weights["clarity"],
                "feedback": "Offline mode: Basic check passed."
            },
            "actionability": {
                "score": actionability_score,
                "weight": weights["actionability"],
                "feedback": "Offline mode: Basic check passed."
            },
            "structure": {
                "score": structure_score,
                "weight": weights["structure"],
                "feedback": f"{'Has markdown headings.' if has_headings else 'No headings found.'} Offline mode check."
            },
            "grammar": {
                "score": grammar_score,
                "weight": weights["grammar"],
                "feedback": "Offline mode: Basic check passed."
            },
            "passed": passed,
            "threshold": settings.QUALITY_THRESHOLD,
            "suggestions": ["Switch to online mode for detailed AI quality validation."],
            "offline_mode": True
        }

        logger.info(f"[Offline Mode] Quality validation complete (auto-pass): overall={overall_score:.3f}")

        return quality_scores

    def validate_quality(self, sop_content: str, organization=None) -> Dict[str, Any]:
        """
        Validate SOP quality with 5-dimension scoring

        Dimensions (with weights):
        1. Completeness (30%) - All necessary sections present
        2. Clarity (25%) - Clear, unambiguous language
        3. Actionability (20%) - Specific, actionable steps
        4. Structure (15%) - Logical organization
        5. Grammar (10%) - Proper grammar and spelling

        Args:
            sop_content: SOP content to validate
            organization: Optional organization object to check deployment mode

        Returns:
            Dictionary with quality scores and feedback

        Raises:
            HTTPException: If validation fails
        """
        try:
            # Check if organization is in offline mode
            is_offline_mode = (
                organization and
                hasattr(organization, 'deployment_mode') and
                organization.deployment_mode == "offline"
            )

            if is_offline_mode:
                logger.info(f"[Offline Mode] Skipping AI quality validation")
                return self._validate_quality_offline(sop_content)
            system_prompt = """You are an expert quality assessor for Standard Operating Procedures.

Evaluate the SOP across these 5 dimensions:

1. **Completeness (30% weight)**: Does it have all necessary sections (Purpose, Scope, Procedure, etc.)? Are all steps covered?
2. **Clarity (25% weight)**: Is the language clear and unambiguous? Can anyone follow it easily?
3. **Actionability (20% weight)**: Are steps specific and actionable? Clear outcomes defined?
4. **Structure (15% weight)**: Is it logically organized? Good use of headings, lists, formatting?
5. **Grammar (10% weight)**: Proper grammar, spelling, and professional language?

For each dimension:
- Score from 0.0 to 1.0 (where 1.0 is perfect)
- Provide 1-2 sentence feedback on what's good or needs improvement

Return ONLY a JSON object with this structure:
{
    "completeness": {
        "score": 0.0-1.0,
        "feedback": "Brief feedback"
    },
    "clarity": {
        "score": 0.0-1.0,
        "feedback": "Brief feedback"
    },
    "actionability": {
        "score": 0.0-1.0,
        "feedback": "Brief feedback"
    },
    "structure": {
        "score": 0.0-1.0,
        "feedback": "Brief feedback"
    },
    "grammar": {
        "score": 0.0-1.0,
        "feedback": "Brief feedback"
    },
    "suggestions": ["List 2-3 specific improvements if overall score < 0.9"]
}

Be strict but fair. Only give 0.9+ scores to truly excellent SOPs."""

            response = self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                temperature=0,  # Consistent scoring
                system=system_prompt,
                messages=[
                    {
                        "role": "user",
                        "content": f"Evaluate this SOP:\n\n{sop_content}",
                    }
                ],
            )

            # Parse JSON response
            import json
            scores_text = response.content[0].text
            if "```json" in scores_text:
                scores_text = scores_text.split("```json")[1].split("```")[0].strip()
            elif "```" in scores_text:
                scores_text = scores_text.split("```")[1].split("```")[0].strip()

            scores = json.loads(scores_text)

            # Calculate weighted overall score
            weights = {
                "completeness": 0.30,
                "clarity": 0.25,
                "actionability": 0.20,
                "structure": 0.15,
                "grammar": 0.10,
            }

            overall_score = sum(
                scores[dimension]["score"] * weights[dimension]
                for dimension in weights
            )

            # Format response
            quality_scores = {
                "overall": round(overall_score, 3),
                "completeness": {
                    "score": scores["completeness"]["score"],
                    "weight": weights["completeness"],
                    "feedback": scores["completeness"]["feedback"],
                },
                "clarity": {
                    "score": scores["clarity"]["score"],
                    "weight": weights["clarity"],
                    "feedback": scores["clarity"]["feedback"],
                },
                "actionability": {
                    "score": scores["actionability"]["score"],
                    "weight": weights["actionability"],
                    "feedback": scores["actionability"]["feedback"],
                },
                "structure": {
                    "score": scores["structure"]["score"],
                    "weight": weights["structure"],
                    "feedback": scores["structure"]["feedback"],
                },
                "grammar": {
                    "score": scores["grammar"]["score"],
                    "weight": weights["grammar"],
                    "feedback": scores["grammar"]["feedback"],
                },
                "passed": overall_score >= settings.QUALITY_THRESHOLD,
                "threshold": settings.QUALITY_THRESHOLD,
                "suggestions": scores.get("suggestions", []),
            }

            return quality_scores

        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Quality validation failed: {str(e)}",
            )


# Singleton instance
ai_service = AIService()
