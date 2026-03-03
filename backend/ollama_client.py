import json
import logging
import time
from collections.abc import AsyncGenerator

import httpx

logger = logging.getLogger("equihealth.ollama")

OLLAMA_URL = "http://localhost:11434/api/generate"

ANALYSIS_PROMPT = """You are an industrial equipment health analyst. Analyze the following sensor readings and predict maintenance needs.

Equipment Type: {equipment_type}

Current Sensor Readings:
- Temperature: {temperature_celsius}°C
- Vibration: {vibration_mm_s} mm/s
- Pressure: {pressure_psi} PSI
- Operating Hours: {operating_hours}

Recent Reading History:
{recent_readings}

Based on these readings, provide your analysis in the following JSON format:
{{
  "status": "healthy" | "warning" | "critical",
  "confidence": 0.0 to 1.0,
  "reasoning": "Brief explanation of your assessment",
  "recommended_action": "What maintenance action to take, if any"
}}

Consider these general thresholds:
- Temperature: Normal 20-70°C, Warning 70-90°C, Critical >90°C
- Vibration: Normal 0-5 mm/s, Warning 5-10 mm/s, Critical >10 mm/s
- Pressure: Depends on equipment type, but sudden changes are concerning
- Operating Hours: Higher hours increase maintenance likelihood

Respond ONLY with the JSON object, no other text."""


def format_recent_readings(readings: list[dict]) -> str:
    if not readings:
        return "No previous readings available."
    lines = []
    for r in readings:
        lines.append(
            f"  - Temp: {r['temperature_celsius']}°C, "
            f"Vibration: {r['vibration_mm_s']} mm/s, "
            f"Pressure: {r['pressure_psi']} PSI, "
            f"Hours: {r['operating_hours']}"
        )
    return "\n".join(lines)


def rule_based_fallback(
    temperature_celsius: float,
    vibration_mm_s: float,
    pressure_psi: float,
    operating_hours: float,
) -> dict:
    """Simple rule-based prediction when Ollama is unavailable."""
    logger.info("[FALLBACK] Using rule-based analysis (no AI model needed)")
    logger.info("[FALLBACK] This is a simple if/else that checks sensor thresholds")

    issues = []

    if temperature_celsius > 90:
        issues.append("critically high temperature")
        logger.info(f"[FALLBACK]   Rule matched: temperature {temperature_celsius}°C > 90°C threshold → critical")
    elif temperature_celsius > 70:
        issues.append("elevated temperature")
        logger.info(f"[FALLBACK]   Rule matched: temperature {temperature_celsius}°C > 70°C threshold → warning")
    else:
        logger.info(f"[FALLBACK]   Temperature {temperature_celsius}°C is within normal range (< 70°C)")

    if vibration_mm_s > 10:
        issues.append("critically high vibration")
        logger.info(f"[FALLBACK]   Rule matched: vibration {vibration_mm_s}mm/s > 10mm/s threshold → critical")
    elif vibration_mm_s > 5:
        issues.append("elevated vibration")
        logger.info(f"[FALLBACK]   Rule matched: vibration {vibration_mm_s}mm/s > 5mm/s threshold → warning")
    else:
        logger.info(f"[FALLBACK]   Vibration {vibration_mm_s}mm/s is within normal range (< 5mm/s)")

    if len(issues) == 0:
        logger.info("[FALLBACK] No issues found → status: healthy")
        return {
            "status": "healthy",
            "confidence": 0.7,
            "reasoning": "All sensor readings are within normal operating ranges. (Rule-based fallback)",
            "recommended_action": "Continue normal monitoring schedule.",
        }
    elif any("critically" in i for i in issues):
        logger.info(f"[FALLBACK] Critical issues found → status: critical")
        return {
            "status": "critical",
            "confidence": 0.75,
            "reasoning": f"Detected: {', '.join(issues)}. Immediate attention needed. (Rule-based fallback)",
            "recommended_action": "Schedule immediate maintenance inspection.",
        }
    else:
        logger.info(f"[FALLBACK] Warning issues found → status: warning")
        return {
            "status": "warning",
            "confidence": 0.7,
            "reasoning": f"Detected: {', '.join(issues)}. Monitor closely. (Rule-based fallback)",
            "recommended_action": "Schedule maintenance within the next few days.",
        }


async def analyze_reading(
    equipment_type: str,
    temperature_celsius: float,
    vibration_mm_s: float,
    pressure_psi: float,
    operating_hours: float,
    recent_readings: list[dict] | None = None,
) -> dict:
    prompt = ANALYSIS_PROMPT.format(
        equipment_type=equipment_type,
        temperature_celsius=temperature_celsius,
        vibration_mm_s=vibration_mm_s,
        pressure_psi=pressure_psi,
        operating_hours=operating_hours,
        recent_readings=format_recent_readings(recent_readings or []),
    )

    logger.info("[OLLAMA] ── AI Analysis Pipeline ──")
    logger.info(f"[OLLAMA] Building prompt for equipment type: {equipment_type}")
    logger.info(f"[OLLAMA] Prompt includes {len(recent_readings or [])} previous readings for context")
    logger.info(f"[OLLAMA] Sending HTTP POST to {OLLAMA_URL}")
    logger.info(f"[OLLAMA] Payload: model='llama3.2', format='json', stream=false")
    logger.info(f"[OLLAMA] (format='json' tells Ollama to constrain the LLM output to valid JSON)")

    try:
        start = time.time()
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                OLLAMA_URL,
                json={
                    "model": "llama3.2",
                    "prompt": prompt,
                    "format": "json",
                    "stream": False,
                },
            )
            response.raise_for_status()

        elapsed = time.time() - start
        logger.info(f"[OLLAMA] Response received in {elapsed:.1f}s (this is the LLM inference time)")

        result = response.json()
        raw_response = result["response"]
        logger.info(f"[OLLAMA] Raw LLM response: {raw_response}")

        logger.info("[OLLAMA] Parsing JSON from LLM response...")
        analysis = json.loads(raw_response)

        # Validate and sanitize
        logger.info("[OLLAMA] Validating AI output (never trust raw LLM output!):")
        valid_statuses = {"healthy", "warning", "critical"}
        if analysis.get("status") not in valid_statuses:
            logger.info(f"[OLLAMA]   ⚠ Invalid status '{analysis.get('status')}' — defaulting to 'warning'")
            analysis["status"] = "warning"
        else:
            logger.info(f"[OLLAMA]   ✓ Status '{analysis['status']}' is valid")

        confidence = float(analysis.get("confidence", 0.5))
        analysis["confidence"] = max(0.0, min(1.0, confidence))
        logger.info(f"[OLLAMA]   ✓ Confidence clamped to [0,1]: {analysis['confidence']:.2f}")

        if not analysis.get("reasoning"):
            analysis["reasoning"] = "Analysis completed."
            logger.info("[OLLAMA]   ⚠ No reasoning provided — using default")
        else:
            logger.info(f"[OLLAMA]   ✓ Reasoning: {analysis['reasoning'][:80]}...")

        if not analysis.get("recommended_action"):
            analysis["recommended_action"] = "Continue monitoring."
            logger.info("[OLLAMA]   ⚠ No action provided — using default")
        else:
            logger.info(f"[OLLAMA]   ✓ Action: {analysis['recommended_action'][:80]}...")

        logger.info("[OLLAMA] ── AI analysis complete ──")
        return analysis

    except Exception as e:
        logger.info(f"[OLLAMA] ✗ Ollama request failed: {e}")
        logger.info("[OLLAMA] Falling back to rule-based analysis (the demo keeps working!)")
        logger.info("[OLLAMA] (In production, you'd alert on this and retry, or queue for later)")
        return rule_based_fallback(
            temperature_celsius, vibration_mm_s, pressure_psi, operating_hours
        )


# ──────────────────────────────────────────────────────────────
#  STREAMING AI ANALYSIS
#  This is the streaming version of analyze_reading(). Instead
#  of waiting for the entire response, it yields individual
#  tokens as they arrive from Ollama. This lets the frontend
#  show text appearing word-by-word — like ChatGPT.
#
#  It's an "async generator" — a function that produces values
#  over time using `yield` instead of `return`.
#
#  The flow:
#  1. Send request to Ollama with stream=True
#  2. Read response line by line (each line is a JSON object)
#  3. Yield each token (piece of text) as a string
#  4. After stream ends, parse the accumulated text as JSON
#  5. Yield a final dict with {"done": True, "analysis": {...}}
# ──────────────────────────────────────────────────────────────
async def analyze_reading_stream(
    equipment_type: str,
    temperature_celsius: float,
    vibration_mm_s: float,
    pressure_psi: float,
    operating_hours: float,
    recent_readings: list[dict] | None = None,
) -> AsyncGenerator[str | dict, None]:
    prompt = ANALYSIS_PROMPT.format(
        equipment_type=equipment_type,
        temperature_celsius=temperature_celsius,
        vibration_mm_s=vibration_mm_s,
        pressure_psi=pressure_psi,
        operating_hours=operating_hours,
        recent_readings=format_recent_readings(recent_readings or []),
    )

    logger.info("[OLLAMA STREAM] ── Streaming AI Analysis ──")
    logger.info(f"[OLLAMA STREAM] Sending request with stream=True")
    logger.info(f"[OLLAMA STREAM] Tokens will arrive one at a time and be forwarded to the browser")

    try:
        accumulated = ""
        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream(
                "POST",
                OLLAMA_URL,
                json={
                    "model": "llama3.2",
                    "prompt": prompt,
                    "format": "json",
                    "stream": True,
                },
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.strip():
                        continue
                    chunk = json.loads(line)
                    token = chunk.get("response", "")
                    if token:
                        accumulated += token
                        yield token  # Send token to frontend immediately
                    if chunk.get("done", False):
                        break

        logger.info(f"[OLLAMA STREAM] Stream complete — accumulated {len(accumulated)} characters")
        logger.info(f"[OLLAMA STREAM] Parsing accumulated text as JSON...")

        # Parse the full accumulated response
        analysis = json.loads(accumulated)

        # Same validation as the non-streaming version
        valid_statuses = {"healthy", "warning", "critical"}
        if analysis.get("status") not in valid_statuses:
            analysis["status"] = "warning"
        confidence = float(analysis.get("confidence", 0.5))
        analysis["confidence"] = max(0.0, min(1.0, confidence))
        if not analysis.get("reasoning"):
            analysis["reasoning"] = "Analysis completed."
        if not analysis.get("recommended_action"):
            analysis["recommended_action"] = "Continue monitoring."

        logger.info(f"[OLLAMA STREAM] Parsed result: status={analysis['status']}, confidence={analysis['confidence']:.0%}")
        yield {"done": True, "analysis": analysis}

    except Exception as e:
        logger.info(f"[OLLAMA STREAM] ✗ Streaming failed: {e}")
        logger.info("[OLLAMA STREAM] Falling back to rule-based analysis")
        fallback = rule_based_fallback(
            temperature_celsius, vibration_mm_s, pressure_psi, operating_hours
        )
        # Yield the fallback reasoning as a single chunk, then the done signal
        yield fallback["reasoning"]
        yield {"done": True, "analysis": fallback}
