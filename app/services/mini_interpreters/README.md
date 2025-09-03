# Astro Ratan Mini LLM Interpreter Layer

## Overview

This module provides modular, scalable chart interpreters using GPT-4o mini for comprehensive Vedic astrology analysis. Each interpreter is designed to work independently while sharing common infrastructure for caching, prompting, and LLM integration.

## Supported Chart Types

### Main Charts
- **D1 (Natal)**: Main birth chart - personality, life themes, core analysis
- **D9 (Navamsa)**: Marriage, spouse characteristics, spiritual strength
- **D10 (Dasamsa)**: Career, profession, achievements, recognition

### Divisional Charts
- **D2 (Hora)**: Wealth, fortune, financial prospects
- **D3 (Drekkana)**: Siblings, courage, short journeys
- **D4 (Chaturthamsha)**: Property, assets, material comforts
- **D7 (Saptamsa)**: Children, creativity, progeny
- **D12 (Dwadashamsha)**: Parents, ancestry, family lineage
- **D27 (Bhamsha)**: Strength, weakness, overall vitality
- **D30 (Trimsamsa)**: Misfortune, evil, protective measures

### Specialized Charts
- **Moon Chart**: Emotional patterns, mental strength, maternal influence
- **Bhava Chart**: House-based analysis using equal house system
- **Dashas**: Planetary periods (±6 months Sookshma range)
- **Astakavarga**: Ashtakvarga strength analysis
- **Transit**: Current planetary movements and effects
- **Derived**: Composite and derivative chart analysis

## Architecture

### Core Components

```
mini_interpreters/
├── base.py                 # Abstract base class
├── chart_registry.py       # Central registry and factory
├── llm_client.py          # GPT-4o mini wrapper
├── prompt_builder.py      # Prompt generation utilities
├── utils.py               # Validation and formatting
├── natal_interpreter.py   # D1 implementation (complete)
├── d9_interpreter.py      # D9 implementation (with TODOs)
├── d10_interpreter.py     # D10 implementation (with TODOs)
├── moon_interpreter.py    # Moon chart (with TODOs)
├── bhava_interpreter.py   # Bhava chart (with TODOs)
├── dasha_interpreter.py   # Dasha periods (with TODOs)
├── [other interpreters]   # Additional chart types
└── README.md              # This file
```

### Design Principles

1. **Modularity**: Each interpreter is self-contained and testable
2. **Scalability**: Easy to add new chart types without breaking existing functionality
3. **Caching**: Static charts (D1, D9, D10) are cached; dynamic content (dashas, transits) regenerated
4. **Async/Await**: Full async support for production scalability
5. **Error Handling**: Comprehensive error handling and logging
6. **Clean Architecture**: Separation of concerns between data, prompts, and LLM calls

## Usage

### Basic Usage

```python
from app.services.mini_interpreters import NatalMiniInterpreter

# Create interpreter instance
interpreter = NatalMiniInterpreter(user_id="user_123")

# Generate interpretation
result = await interpreter.interpret()
print(result)
```

### Using the Registry

```python
from app.services.mini_interpreters import create_interpreter, get_supported_chart_codes

# Get all supported chart types
chart_codes = get_supported_chart_codes()
print(chart_codes)  # ['D1', 'D9', 'D10', 'MOON', 'BHAVA', ...]

# Create interpreter using factory
interpreter = create_interpreter('D9', user_id="user_123")
if interpreter:
    result = await interpreter.interpret()
```

### With Chart Data

```python
# Provide chart data directly
chart_data = {
    "planets": [...],
    "houses": [...],
    "ascendant": {...}
}

interpreter = D9MiniInterpreter(user_id="user_123", chart_data=chart_data)
result = await interpreter.interpret()
```

## Implementation Status

| Interpreter | Status | Notes |
|-------------|--------|-------|
| D1 (Natal) | ✅ Complete | Fully implemented with caching |
| D9 (Navamsa) | ⏳ Structure Ready | TODOs for prompt and validation |
| D10 (Dasamsa) | ⏳ Structure Ready | TODOs for prompt and validation |
| Moon Chart | ⏳ Structure Ready | TODOs for derivation logic |
| Bhava Chart | ⏳ Structure Ready | TODOs for equal house system |
| Dasha Periods | ⏳ Structure Ready | TODOs for calculation logic |
| D2-D30 Charts | ⏳ Placeholder | Basic structure, needs implementation |
| Astakavarga | ⏳ Placeholder | Basic structure, needs implementation |
| Transit | ⏳ Placeholder | Basic structure, needs implementation |
| Derived | ⏳ Placeholder | Basic structure, needs implementation |

## Development Roadmap

### Phase 1: Core Divisional Charts (Current)
- [x] D1 (Natal) - Complete
- [ ] D9 (Navamsa) - Implement prompt builder and validation
- [ ] D10 (Dasamsa) - Implement prompt builder and validation
- [ ] Moon Chart - Implement derivation from natal chart
- [ ] Bhava Chart - Implement equal house system

### Phase 2: Specialized Analysis
- [ ] Dasha Periods - Implement Vimshottari calculation
- [ ] Astakavarga - Implement strength analysis
- [ ] Transit Analysis - Implement current planetary movements

### Phase 3: Additional Divisional Charts
- [ ] D2 (Hora) - Wealth analysis
- [ ] D3 (Drekkana) - Siblings analysis
- [ ] D4 (Chaturthamsha) - Property analysis
- [ ] D7 (Saptamsa) - Children analysis
- [ ] D12 (Dwadashamsha) - Parents analysis
- [ ] D27 (Bhamsha) - Strength analysis
- [ ] D30 (Trimsamsa) - Misfortune analysis

### Phase 4: Advanced Features
- [ ] Multi-chart interpretation plans (e.g., D1 + D9 + D10 batch)
- [ ] Async queuing for slow GPT calls
- [ ] Pre-warm Redis cache for user login
- [ ] Retries and metrics for llm_client
- [ ] Composite chart analysis

## Testing

### Unit Tests Structure

```
tests/
├── mini_interpreters/
│   ├── test_natal_interpreter.py
│   ├── test_d9_interpreter.py
│   ├── test_d10_interpreter.py
│   ├── test_moon_interpreter.py
│   ├── test_bhava_interpreter.py
│   ├── test_dasha_interpreter.py
│   ├── test_chart_registry.py
│   └── test_prompt_builder.py
```

### Sample Test

```python
import pytest
from app.services.mini_interpreters import D9MiniInterpreter

@pytest.mark.asyncio
async def test_d9_interpreter_minimum_valid():
    interpreter = D9MiniInterpreter(user_id="test_user", chart_data=minimal_d9_data)
    result = await interpreter.interpret()
    assert isinstance(result, str)
    assert "Navamsa" in result or "D9" in result
```

## Configuration

### Environment Variables

```bash
# OpenAI Configuration
OPENAI_API_KEY=your_api_key_here
OPENAI_MINI_MODEL=gpt-4o-mini

# Redis Configuration (for caching)
REDIS_URL=redis://localhost:6379

# Logging Level
LOG_LEVEL=INFO
```

### Settings

```python
# In app/core/config.py
class Settings:
    OPENAI_API_KEY: str
    OPENAI_MINI_MODEL: str = "gpt-4o-mini"
    REDIS_URL: str = "redis://localhost:6379"
```

## Error Handling

All interpreters include comprehensive error handling:

- **Validation Errors**: Invalid chart data structure
- **API Errors**: OpenAI API failures with retry logic
- **Cache Errors**: Redis connection issues (graceful degradation)
- **Data Errors**: Missing birth data or chart generation failures

## Performance Considerations

### Caching Strategy

- **Static Charts**: D1, D9, D10, etc. - cached indefinitely
- **Dynamic Content**: Dashas, Transits - regenerated on each call
- **Cache Keys**: Standardized format `chart:{user_id}:{chart_type}_interpreted`

### Optimization

- **Reuse Connections**: Single OpenAI client instance
- **Async Operations**: Non-blocking I/O for all operations
- **Error Boundaries**: Isolated failures don't affect other interpreters
- **Memory Management**: Efficient chart data handling

## Contributing

### Adding New Interpreters

1. **Create interpreter file**: `dx_interpreter.py` following the pattern
2. **Add to registry**: Update `chart_registry.py` with new chart code
3. **Create prompt builder**: Add `build_dx_prompt()` function
4. **Add to __init__.py**: Include in exports
5. **Write tests**: Add corresponding test file
6. **Update README**: Add to status table and documentation

### Code Standards

- Follow async/await patterns
- Include comprehensive error handling
- Add detailed logging
- Write docstrings for all methods
- Include TODOs for incomplete features
- Follow existing naming conventions

## Future Enhancements

- **ML Integration**: Custom fine-tuned models for specific chart types
- **Multi-language Support**: Interpretations in different languages
- **Real-time Updates**: WebSocket support for live interpretations
- **Batch Processing**: Multiple chart analysis in single request
- **Analytics**: Interpretation usage and effectiveness metrics
- **Export Options**: PDF, JSON, structured data formats

## Support

For questions or issues:
1. Check the existing TODOs in relevant interpreter files
2. Review the test files for usage examples
3. Consult the chart registry for supported operations
4. Check logs for detailed error information

---

*This interpreter layer is designed to be production-ready, scalable, and maintainable. Each component is modular and can be developed, tested, and deployed independently.*
