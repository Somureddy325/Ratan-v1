"""
OpenAI API Mock Service
======================

Mock implementation of OpenAI API for local testing.
Returns realistic responses for chat completions as specified in TEST_PLAN.md Section 5.

Usage:
    python tests/mocks/openai_mock.py
    
Endpoints:
    POST /v1/chat/completions - Mock chat completions
    GET /health - Health check endpoint
    
Author: Astro Ratan Development Team
Created: August 26, 2025
Purpose: Phase 4 Docker Infrastructure - Mock Services
"""

from flask import Flask, jsonify, request
import json
import time
import uuid
from datetime import datetime

app = Flask(__name__)

# Mock OpenAI responses for astrological interpretation
SAMPLE_INTERPRETATIONS = [
    {
        "interpretation": "Your natal chart reveals a strong emphasis on transformation and spiritual growth. The prominent placement of Mars in your 8th house suggests a natural ability to navigate life's deeper mysteries and emerge stronger from challenges. This configuration often indicates someone who possesses remarkable resilience and the capacity to help others through their own transformative journeys.",
        "key_themes": ["transformation", "resilience", "spiritual_growth", "healing_abilities"],
        "planetary_influences": ["mars_8th_house", "jupiter_trine_pluto", "moon_in_scorpio"]
    },
    {
        "interpretation": "The conjunction of Venus and Jupiter in your chart creates a beautiful harmony between love, wisdom, and abundance. This aspect suggests someone who naturally attracts prosperity and meaningful relationships. Your approach to life is likely optimistic and generous, with a strong appreciation for beauty, art, and philosophical understanding.",
        "key_themes": ["abundance", "relationships", "artistic_talents", "philosophical_wisdom"],
        "planetary_influences": ["venus_jupiter_conjunction", "sun_in_sagittarius", "mercury_in_libra"]
    },
    {
        "interpretation": "Saturn's placement in your 10th house indicates a strong drive for professional achievement and recognition. While this placement may bring initial challenges in career matters, it ultimately leads to lasting success built on solid foundations. You likely have excellent organizational skills and the discipline needed to reach your long-term goals.",
        "key_themes": ["career_success", "discipline", "authority", "long_term_planning"],
        "planetary_influences": ["saturn_10th_house", "capricorn_influence", "mars_trine_saturn"]
    }
]

def generate_interpretation_response(prompt_text, user_data=None):
    """Generate mock interpretation response based on prompt"""
    
    # Select appropriate interpretation based on prompt content
    if "transformation" in prompt_text.lower() or "8th house" in prompt_text.lower():
        base_interpretation = SAMPLE_INTERPRETATIONS[0]
    elif "venus" in prompt_text.lower() or "jupiter" in prompt_text.lower():
        base_interpretation = SAMPLE_INTERPRETATIONS[1]
    elif "saturn" in prompt_text.lower() or "career" in prompt_text.lower():
        base_interpretation = SAMPLE_INTERPRETATIONS[2]
    else:
        # Default comprehensive interpretation
        base_interpretation = {
            "interpretation": "Your astrological chart presents a fascinating blend of energies that speak to both your innate potential and life path. The planetary positions at your birth time create a unique cosmic fingerprint that influences various aspects of your personality, relationships, and life journey. Each placement offers insights into your strengths, challenges, and opportunities for growth.",
            "key_themes": ["personal_growth", "cosmic_influences", "life_path", "potential_realization"],
            "planetary_influences": ["sun_moon_relationship", "ascendant_effects", "planetary_aspects"]
        }
    
    # Enhance interpretation with additional context
    enhanced_interpretation = f"{base_interpretation['interpretation']}\n\n"
    
    if user_data:
        enhanced_interpretation += f"Based on your birth details, the cosmic energies were particularly aligned to support your unique path. "
    
    enhanced_interpretation += "This interpretation considers the intricate relationships between all planetary bodies and their influence on your personal evolution."
    
    return {
        "content": enhanced_interpretation,
        "themes": base_interpretation["key_themes"],
        "influences": base_interpretation["planetary_influences"],
        "confidence_score": 0.87,
        "interpretation_type": "comprehensive_natal_analysis"
    }

@app.route('/v1/chat/completions', methods=['POST'])
def chat_completions():
    """
    Mock OpenAI chat completions endpoint.
    
    Request Body:
        model: Model name (ignored in mock)
        messages: Array of message objects
        temperature: Sampling temperature (optional)
        max_tokens: Maximum tokens (optional)
        
    Returns:
        JSON: OpenAI-compatible response format
    """
    try:
        data = request.json or {}
        messages = data.get('messages', [])
        model = data.get('model', 'gpt-4')
        temperature = data.get('temperature', 0.7)
        max_tokens = data.get('max_tokens', 1000)
        
        if not messages:
            return jsonify({"error": "Messages array is required"}), 400
        
        # Extract the last user message
        user_message = None
        for msg in reversed(messages):
            if msg.get('role') == 'user':
                user_message = msg.get('content', '')
                break
        
        if not user_message:
            return jsonify({"error": "No user message found"}), 400
        
        # Generate interpretation response
        interpretation = generate_interpretation_response(user_message)
        
        # Format response in OpenAI format
        response = {
            "id": f"chatcmpl-{uuid.uuid4().hex[:10]}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": interpretation["content"]
                    },
                    "finish_reason": "stop"
                }
            ],
            "usage": {
                "prompt_tokens": len(user_message.split()) * 1.3,  # Rough estimate
                "completion_tokens": len(interpretation["content"].split()) * 1.3,
                "total_tokens": (len(user_message) + len(interpretation["content"])) // 4
            },
            "mock_metadata": {
                "themes": interpretation["themes"],
                "influences": interpretation["influences"],
                "confidence_score": interpretation["confidence_score"],
                "interpretation_type": interpretation["interpretation_type"],
                "generation_time": time.time()
            }
        }
        
        # Log request for debugging
        print(f"[MOCK-OPENAI] Generated response for prompt length: {len(user_message)} chars")
        print(f"[MOCK-OPENAI] Response length: {len(interpretation['content'])} chars")
        
        return jsonify(response)
        
    except Exception as e:
        print(f"[MOCK-OPENAI] Error generating response: {str(e)}")
        return jsonify({
            "error": {
                "message": f"Mock API error: {str(e)}",
                "type": "mock_server_error",
                "code": "internal_error"
            }
        }), 500

@app.route('/v1/models', methods=['GET'])
def list_models():
    """Mock models endpoint"""
    return jsonify({
        "object": "list",
        "data": [
            {
                "id": "gpt-4",
                "object": "model",
                "created": 1687882410,
                "owned_by": "openai-mock"
            },
            {
                "id": "gpt-3.5-turbo",
                "object": "model", 
                "created": 1677610602,
                "owned_by": "openai-mock"
            }
        ]
    })

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for monitoring"""
    return jsonify({
        "status": "healthy",
        "service": "openai_mock",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",
        "endpoints": ["/v1/chat/completions", "/v1/models", "/health"],
        "supported_models": ["gpt-4", "gpt-3.5-turbo"]
    })

@app.route('/v1/chat/completions/stream', methods=['POST'])
def chat_completions_stream():
    """Mock streaming endpoint (returns non-streaming response)"""
    print("[MOCK-OPENAI] Streaming endpoint called, returning non-streaming response")
    return chat_completions()

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        "error": {
            "message": "Endpoint not found",
            "type": "invalid_request_error",
            "code": "not_found"
        },
        "available_endpoints": ["/v1/chat/completions", "/v1/models", "/health"]
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        "error": {
            "message": f"Internal server error: {str(error)}",
            "type": "server_error", 
            "code": "internal_error"
        }
    }), 500

if __name__ == '__main__':
    print("Starting OpenAI Mock Service...")
    print("Endpoints available:")
    print("  POST /v1/chat/completions - Mock chat completions")
    print("  POST /v1/chat/completions/stream - Mock streaming completions")
    print("  GET  /v1/models - List available models")
    print("  GET  /health - Health check")
    print("Server running on http://localhost:5002")
    
    app.run(host='0.0.0.0', port=5002, debug=True)
