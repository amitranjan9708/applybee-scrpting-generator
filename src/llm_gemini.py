import os
import google.generativeai as genai

try:
    from browser_use.llm.views import ChatInvokeUsage, ChatInvokeCompletion
except ImportError:
    # Fallback if browser-use is not installed
    from pydantic import BaseModel
    class ChatInvokeUsage(BaseModel):
        prompt_tokens: int = 0
        prompt_cached_tokens: int | None = None
        prompt_cache_creation_tokens: int | None = None
        prompt_image_tokens: int | None = None
        completion_tokens: int = 0
        total_tokens: int = 0
        
        class Config:
            # Allow None for optional fields
            pass
    
    class ChatInvokeCompletion(BaseModel):
        completion: str
        thinking: str | None = None
        redacted_thinking: str | None = None
        usage: ChatInvokeUsage | None = None
        stop_reason: str | None = None

class GeminiLLM:
    """Minimal Gemini adapter compatible with latest browser-use"""

    provider = "gemini"  # <-- REQUIRED so browser-use doesn't treat it as internal

    def __init__(self, model="gemini-1.5-flash", temperature=0.2):
        self.model_name = model  # Keep original for browser-use display
        self.temperature = temperature
        genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
        
        # Try to list available models to find the correct name
        self.available_models = []
        try:
            for m in genai.list_models():
                if 'generateContent' in m.supported_generation_methods:
                    model_name = m.name.replace('models/', '')
                    self.available_models.append(model_name)
        except Exception:
            # If listing fails, use default model names
            pass
        
        # Map old model names to newer available models
        self.model_mapping = {
            "gemini-1.5-flash": ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-flash-latest"],
            "gemini-1.5-pro": ["gemini-2.5-pro", "gemini-2.0-pro-exp", "gemini-pro-latest"],
        }
        
        # Map user-friendly model names to actual API model names
        if model == "gemini-1.5-flash":
            self.model = "gemini-1.5-flash"
        elif model == "gemini-1.5-pro":
            self.model = "gemini-1.5-pro"
        else:
            self.model = model

    async def acompletion(self, prompt: str, output_format=None):
        """browser-use expects response object with usage attribute"""
        import json
        # Build list of models to try
        models_to_try = []
        
        # If we have available models from listing, prioritize those
        if self.available_models:
            # Filter to models that match our desired model type
            if self.model == "gemini-1.5-flash":
                # Try newer flash models first, then fallback
                flash_models = [m for m in self.available_models if 'flash' in m.lower() and '2.5' in m.lower()]
                flash_models += [m for m in self.available_models if 'flash' in m.lower() and '2.0' in m.lower()]
                flash_models += [m for m in self.available_models if 'flash' in m.lower() and m not in flash_models]
                # Add mapped alternatives
                if self.model in self.model_mapping:
                    for alt_model in self.model_mapping[self.model]:
                        if alt_model in self.available_models and alt_model not in flash_models:
                            flash_models.append(alt_model)
                models_to_try = flash_models[:10]  # Limit to first 10 to avoid too many attempts
            elif self.model == "gemini-1.5-pro":
                # Try newer pro models first
                pro_models = [m for m in self.available_models if 'pro' in m.lower() and 'flash' not in m.lower() and '2.5' in m.lower()]
                pro_models += [m for m in self.available_models if 'pro' in m.lower() and 'flash' not in m.lower() and '2.0' in m.lower()]
                pro_models += [m for m in self.available_models if 'pro' in m.lower() and 'flash' not in m.lower() and m not in pro_models]
                # Add mapped alternatives
                if self.model in self.model_mapping:
                    for alt_model in self.model_mapping[self.model]:
                        if alt_model in self.available_models and alt_model not in pro_models:
                            pro_models.append(alt_model)
                models_to_try = pro_models[:10]
            else:
                models_to_try = [self.model] if self.model in self.available_models else self.available_models[:5]
        else:
            # Fallback: use model mapping for newer models
            if self.model in self.model_mapping:
                models_to_try = self.model_mapping[self.model]
            else:
                models_to_try = [self.model]
        
        # Build generation config and modify prompt if needed for structured output
        generation_config_dict = {}
        modified_prompt = prompt
        if output_format is not None:
            # Use JSON mode for structured output
            generation_config_dict['response_mime_type'] = 'application/json'
            # Try to add response_schema to force correct structure
            try:
                from browser_use.llm.schema import SchemaOptimizer
                from typing import Any
                optimized_schema = SchemaOptimizer.create_gemini_optimized_schema(output_format)
                
                # Check if schema contains anyOf (which Gemini doesn't support)
                def has_anyof(obj: Any) -> bool:
                    """Check if schema contains anyOf"""
                    if isinstance(obj, dict):
                        if 'anyOf' in obj or 'oneOf' in obj or 'allOf' in obj:
                            return True
                        return any(has_anyof(v) for v in obj.values())
                    elif isinstance(obj, list):
                        return any(has_anyof(item) for item in obj)
                    return False
                
                # If schema has anyOf, skip response_schema and add schema to prompt
                if has_anyof(optimized_schema):
                    # Don't add response_schema, but add schema instructions to prompt
                    # Get JSON schema for prompt instructions
                    try:
                        json_schema = SchemaOptimizer.create_optimized_json_schema(output_format)
                        schema_instruction = f"\n\nPlease respond with a valid JSON object that matches this schema: {json.dumps(json_schema, indent=2)}"
                        # Modify prompt to include schema instruction
                        modified_prompt = prompt + schema_instruction
                    except Exception:
                        # If schema generation fails, just use JSON mode without instructions
                        modified_prompt = prompt
                else:
                    # Fix schema for Gemini (same as Google LLM implementation)
                    def _fix_gemini_schema(schema: dict[str, Any]) -> dict[str, Any]:
                                """Convert a Pydantic model to a Gemini-compatible schema."""
                                # Handle $defs and $ref resolution
                                if '$defs' in schema:
                                    defs = schema.pop('$defs')
                                    
                                    def resolve_refs(obj: Any) -> Any:
                                        if isinstance(obj, dict):
                                            if '$ref' in obj:
                                                ref = obj.pop('$ref')
                                                ref_name = ref.split('/')[-1]
                                                if ref_name in defs:
                                                    resolved = defs[ref_name].copy()
                                                    for key, value in obj.items():
                                                        if key != '$ref':
                                                            resolved[key] = value
                                                    return resolve_refs(resolved)
                                                return obj
                                            else:
                                                return {k: resolve_refs(v) for k, v in obj.items()}
                                        elif isinstance(obj, list):
                                            return [resolve_refs(item) for item in obj]
                                        return obj
                                    
                                    schema = resolve_refs(schema)
                                
                                # Remove unsupported properties
                                def clean_schema(obj: Any) -> Any:
                                    if isinstance(obj, dict):
                                        cleaned = {}
                                        for key, value in obj.items():
                                            # Remove unsupported fields: additionalProperties, title, default, anyOf, oneOf, allOf
                                            if key not in ['additionalProperties', 'title', 'default', 'anyOf', 'oneOf', 'allOf']:
                                                cleaned_value = clean_schema(value)
                                                # Handle empty object properties
                                                if (
                                                    key == 'properties'
                                                    and isinstance(cleaned_value, dict)
                                                    and len(cleaned_value) == 0
                                                    and isinstance(obj.get('type', ''), str)
                                                    and obj.get('type', '').upper() == 'OBJECT'
                                                ):
                                                    cleaned['properties'] = {'_placeholder': {'type': 'string'}}
                                                else:
                                                    cleaned[key] = cleaned_value
                                        
                                        # If this is an object type with empty properties, add a placeholder
                                        if (
                                            isinstance(cleaned.get('type', ''), str)
                                            and cleaned.get('type', '').upper() == 'OBJECT'
                                            and 'properties' in cleaned
                                            and isinstance(cleaned['properties'], dict)
                                            and len(cleaned['properties']) == 0
                                        ):
                                            cleaned['properties'] = {'_placeholder': {'type': 'string'}}
                                        
                                        # Remove 'title' from required list if it exists
                                        if 'required' in cleaned and isinstance(cleaned.get('required'), list):
                                            cleaned['required'] = [p for p in cleaned['required'] if p != 'title']
                                        
                                        return cleaned
                                    elif isinstance(obj, list):
                                        return [clean_schema(item) for item in obj]
                                    return obj
                                
                                return clean_schema(schema)
                            
                    gemini_schema = _fix_gemini_schema(optimized_schema)
                    generation_config_dict['response_schema'] = gemini_schema
            except Exception:
                # If schema optimization fails, just use JSON mode without schema
                pass
        
        # Try each model until one works
        last_error = None
        for model_name in models_to_try:
            try:
                # Create model
                model = genai.GenerativeModel(model_name)
                
                # Use generate_content_async if available, otherwise use sync version
                # Pass generation_config as a parameter to generate_content if provided
                # Use modified_prompt which may include schema instructions
                if hasattr(model, 'generate_content_async'):
                    if generation_config_dict:
                        response = await model.generate_content_async(modified_prompt, generation_config=generation_config_dict)
                    else:
                        response = await model.generate_content_async(modified_prompt)
                else:
                    # Run sync version in executor to avoid blocking
                    import asyncio
                    loop = asyncio.get_event_loop()
                    if generation_config_dict:
                        response = await loop.run_in_executor(
                            None, 
                            lambda: model.generate_content(modified_prompt, generation_config=generation_config_dict)
                        )
                    else:
                        response = await loop.run_in_executor(
                            None, 
                            lambda: model.generate_content(modified_prompt)
                        )
                # Extract text and usage info from response
                response_text = response.text.strip()
                # Try to extract usage information if available
                usage_info = None
                if hasattr(response, 'usage_metadata') and response.usage_metadata is not None:
                    usage_metadata = response.usage_metadata
                    # Extract image tokens if available
                    image_tokens = 0
                    if hasattr(usage_metadata, 'prompt_tokens_details') and usage_metadata.prompt_tokens_details:
                        # Check if there are image tokens in the details
                        for detail in usage_metadata.prompt_tokens_details:
                            if hasattr(detail, 'modality') and hasattr(detail, 'token_count'):
                                # Check if it's an image modality (this might vary by API version)
                                if str(detail.modality) == 'IMAGE' or 'image' in str(detail.modality).lower():
                                    image_tokens += detail.token_count or 0
                    
                    usage_info = ChatInvokeUsage(
                        prompt_tokens=usage_metadata.prompt_token_count or 0,
                        completion_tokens=(usage_metadata.candidates_token_count or 0) + (getattr(usage_metadata, 'thoughts_token_count', 0) or 0),
                        total_tokens=usage_metadata.total_token_count or 0,
                        prompt_cached_tokens=getattr(usage_metadata, 'cached_content_token_count', None),
                        prompt_cache_creation_tokens=None,  # Not available from Gemini API
                        prompt_image_tokens=image_tokens if image_tokens > 0 else None
                    )
                else:
                    # Create default usage if metadata not available
                    usage_info = ChatInvokeUsage(
                        prompt_tokens=0,
                        completion_tokens=0,
                        total_tokens=0,
                        prompt_cached_tokens=None,
                        prompt_cache_creation_tokens=None,
                        prompt_image_tokens=None
                    )
                # Handle structured output if output_format is provided
                completion_value = response_text
                if output_format is not None:
                    # Import ValidationError to allow it to propagate
                    from pydantic import ValidationError
                    
                    # Try to parse JSON from the response
                    try:
                        # Try to extract JSON from the response (might be wrapped in markdown code blocks)
                        json_text = response_text
                        # Remove markdown code blocks if present
                        if json_text.startswith('```json'):
                            json_text = json_text[7:].rsplit('```', 1)[0].strip()
                        elif json_text.startswith('```'):
                            json_text = json_text[3:].rsplit('```', 1)[0].strip()
                        
                        # Parse JSON and create instance of output_format using model_validate
                        json_data = json.loads(json_text)
                        completion_value = output_format.model_validate(json_data)
                    except ValidationError:
                        # Let ValidationError propagate - browser-use will handle it
                        raise
                    except json.JSONDecodeError as e:
                        # If JSON parsing fails, try other strategies
                        try:
                            completion_value = output_format.model_validate_json(response_text)
                        except ValidationError:
                            # Let ValidationError propagate
                            raise
                        except Exception:
                            # Last resort: try to find JSON in the text
                            try:
                                import re
                                json_match = re.search(r'\{[\s\S]*\}', response_text, re.DOTALL)
                                if json_match:
                                    json_data = json.loads(json_match.group())
                                    completion_value = output_format.model_validate(json_data)
                                else:
                                    raise ValueError("No JSON found in response")
                            except ValidationError:
                                # Let ValidationError propagate
                                raise
                            except Exception as final_e:
                                # If all parsing fails, raise an error
                                raise ValueError(
                                    f"Failed to parse JSON from Gemini response. "
                                    f"Response text (first 500 chars): {response_text[:500]}... "
                                    f"Error: {str(final_e)}"
                                ) from final_e
                    
                    # Final validation: ensure completion_value is not a string when output_format is provided
                    if isinstance(completion_value, str):
                        raise ValueError(
                            f"Completion is still a string after parsing. "
                            f"This should not happen when output_format is provided. "
                            f"Response text: {response_text[:500]}..."
                        )
                
                # Return ChatInvokeCompletion object that browser-use expects
                return ChatInvokeCompletion(
                    completion=completion_value,
                    usage=usage_info,
                    stop_reason=None  # Could extract from response if available
                )
            except Exception as e:
                last_error = e
                continue
        
        # If all models failed, raise the last error with more context
        error_msg = str(last_error) if last_error else "Unknown error"
        available_info = f" Available models: {self.available_models}" if self.available_models else ""
        raise Exception(f"Failed to use any of the following models: {models_to_try}. Last error: {error_msg}.{available_info} Please check your GEMINI_API_KEY and ensure it has access to Gemini models.")

    async def ainvoke(self, messages, output_format=None):
        """browser-use expects ainvoke method for LLM interface"""
        # Handle list of BaseMessage objects
        if isinstance(messages, list):
            if len(messages) == 0:
                return await self.acompletion("", output_format=output_format)
            
            # Convert messages to a single prompt string
            # Combine all message contents
            prompt_parts = []
            for msg in messages:
                if hasattr(msg, 'content'):
                    content = msg.content
                    if isinstance(content, str):
                        prompt_parts.append(content)
                    elif isinstance(content, list):
                        # Handle content as list of parts (e.g., ContentPartTextParam, ContentPartImageParam)
                        for part in content:
                            if isinstance(part, str):
                                prompt_parts.append(part)
                            elif hasattr(part, 'text'):  # ContentPartTextParam
                                prompt_parts.append(part.text)
                            elif isinstance(part, dict):
                                if 'text' in part:
                                    prompt_parts.append(part['text'])
                                elif 'type' in part and part.get('type') == 'text' and 'text' in part:
                                    prompt_parts.append(part['text'])
                    else:
                        prompt_parts.append(str(content))
                elif isinstance(msg, dict):
                    if 'content' in msg:
                        prompt_parts.append(str(msg['content']))
                else:
                    prompt_parts.append(str(msg))
            
            prompt = "\n".join(prompt_parts)
        elif isinstance(messages, str):
            prompt = messages
        else:
            # Try to extract content from message object
            if hasattr(messages, 'content'):
                prompt = str(messages.content)
            else:
                prompt = str(messages)
        
        return await self.acompletion(prompt, output_format=output_format)
