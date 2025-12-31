"""
This module provides OCI Generative AI model interface for performing inference operations.

It includes functionality for:
- Token counting and character analysis
- Image encoding and base64 conversion
- OCI Generative AI client initialization and management
- Text extraction and JSON parsing from model responses
- Image-based inference with proper resource cleanup
"""
import oci
import base64
import time
import configparser
from typing import Optional, List, Dict, Any
from io import BytesIO
from PIL import Image
import io
import json
import traceback
import re
import logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)



class OCIModel(object):
    """
    OCI Generative AI model interface with memory management.

    Follows the same pattern as BedrockModel for consistency.
    Supports both normal inference and image-based inference with proper
    resource cleanup for images and buffers.
    """

    def __init__(
        self,
        config_path: str = None,
        model_id: str = None,
        compartment_id: str = None,
        config_profile: str = "DEFAULT",
        endpoint: str = None
    ):
        """
        Initialize OCI Generative AI model interface.

        Args:
            config_path: Path to OCI config file (default: ~/.oci/config)
            model_id: OCI model identifier/OCID
            compartment_id: OCI compartment OCID
            config_profile: OCI config profile name (default: "DEFAULT")
            endpoint: OCI service endpoint (optional, will use default if not provided)
        """
        self.config_profile = config_profile
        self.config_path = "./config.ini"

        # Load configuration
        self.config = self._load_config()
        self.model_id = self.config.get("model_id")
        self.compartment_id = self.config.get("compartment_id")
        self.max_tokens = self.config.get("max_tokens", 4096)

        # Initialize client
        self.client = self._initialize_client(endpoint)

    def _load_config(self) -> Dict[str, Any]:
        """
        Load OCI configuration.

        Returns:
            dict: OCI configuration parameters
        """
        logger.info("Loading OCI Generative AI configuration")
        config = configparser.ConfigParser()
        config.read(self.config_path)

        return {
            "max_tokens": 4096,
            "timeout": (10, 300),
            "model_id": config.get('DEFAULT', 'model_id'),
            "compartment_id": config.get('DEFAULT', 'compartment_id'),
        }

    def _initialize_client(self, endpoint: str = None) -> oci.generative_ai_inference.GenerativeAiInferenceClient:
        """
        Initialize OCI Generative AI Inference client.

        Args:
            endpoint: Optional service endpoint (uses default if not provided)

        Returns:
            oci.generative_ai_inference.GenerativeAiInferenceClient: Configured OCI client
        """
        logger.info("Initializing OCI Generative AI Inference client")

        # Load OCI config
        oci_config = oci.config.from_file(self.config_path, self.config_profile)

        # Default endpoint if not provided
        if endpoint is None:
            endpoint = "https://inference.generativeai.us-chicago-1.oci.oraclecloud.com"

        # Create client with retry strategy and timeout
        client = oci.generative_ai_inference.GenerativeAiInferenceClient(
            config=oci_config,
            service_endpoint=endpoint,
            retry_strategy=oci.retry.NoneRetryStrategy(),
            timeout=self.config["timeout"]
        )

        return client

    @staticmethod
    def _encode_image_to_base64(pil_image: Image.Image) -> str:
        """
        Convert PIL image to base64 string.

        This follows the same pattern as BaseModel._encode_image_to_base64()
        in the codebase for consistency.

        Args:
            pil_image: PIL Image object

        Returns:
            str: Base64 encoded image string
        """
        buffer = BytesIO()
        try:
            pil_image.save(buffer, format="PNG")
            base64_str = base64.b64encode(buffer.getvalue()).decode()
            return base64_str
        finally:
            if buffer and not buffer.closed:
                buffer.close()

    @staticmethod
    def _extract_text_from_response(chat_response) -> str:
        """
        Extract text content from OCI chat response.

        Similar to BedrockModel._extract_text_from_response().

        Args:
            chat_response: OCI chat response object

        Returns:
            str: Extracted text content
        """
        try:
            # chat_response.data is always a ChatResult object with structure:
            # ChatResult.chat_response.choices[0].message.content[0].text
            choices = chat_response.data.chat_response.choices

            # Return empty string if no choices or no content
            if not choices or not choices[0].message.content:
                return ""

            # Extract text from first choice's first content item
            text = choices[0].message.content[0].text
            return text if isinstance(text, str) else str(text)

        except Exception as e:
            logger.info(f"Error extracting text from response: {e}")
            return ""

    @staticmethod
    def clean_and_parse_json(text: str) -> Dict[str, Any]:
        """
        Clean and parse JSON response from LLAMA model.

        Removes markdown code blocks and parses JSON string.
        Similar to ExtractionService.clean_and_parse_json().

        Args:
            text: Raw text response from LLAMA (may contain markdown code blocks)

        Returns:
            dict: Parsed JSON object or error dict
        """

        # Handle if text is a JSON string that needs parsing first
        try:
            # Try to parse as JSON string first (in case response.data is a JSON string)
            parsed = json.loads(text)
            if isinstance(parsed, dict) and "chat_response" in parsed:
                # Extract the actual text from nested structure
                text = OCIModel._extract_text_from_response(type('obj', (object,), {'data': parsed})())
        except (json.JSONDecodeError, AttributeError):
            # Not a JSON string, use text as-is
            pass

        # Clean response - remove markdown code blocks
        # Pattern matches: ```json\n at start and \n``` at end
        json_text = re.sub(r"^```json\s*\n|\n\s*```$", "", text, flags=re.MULTILINE).strip()

        # Also handle cases where there might be just ``` without json
        json_text = re.sub(r"^```\s*\n|\n\s*```$", "", json_text, flags=re.MULTILINE).strip()

        # Validate content
        if not json_text:
            logger.info("LLAMA returned empty response after cleaning")
            return {"error": "LLAMA extraction failed: Empty response after processing"}

        # Parse JSON
        try:
            cleaned_json = json.loads(json_text)
            return {"cleaned_json": cleaned_json}
        except json.JSONDecodeError as e:
            logger.info(f"Failed to parse LLAMA response as JSON: {e}")
            preview = json_text
            logger.info(f"Raw response preview: {preview}...")
            return {"error": f"LLAMA extraction failed: Invalid JSON response - {str(e)}"}

    @staticmethod
    def _validate_empty_response(raw_text: str, validate_empty: bool) -> Optional[Dict[str, Any]]:
        """
        Validate if response is empty.

        Args:
            raw_text: Extracted text from response
            validate_empty: Whether to validate for empty response

        Returns:
            Error dict if empty, None otherwise
        """
        if validate_empty and not raw_text:
            logger.info("OCI returned empty response")
            return {"error": "Empty response from OCI model"}
        return None

    @staticmethod
    def _extract_usage_from_response_data(response_data: Any) -> Any:
        """
        Extract usage object from response data.

        Args:
            response_data: Response data (ChatResult object)

        Returns:
            Usage object or empty dict
        """
        # response_data is always a ChatResult object with chat_response.usage structure
        if hasattr(response_data, 'chat_response') and hasattr(response_data.chat_response, 'usage'):
            return response_data.chat_response.usage
        return {}

    @staticmethod
    def _extract_token_values_from_usage(usage: Any) -> Dict[str, Any]:
        """
        Extract token values from usage object.

        Args:
            usage: Usage object (dict or object)

        Returns:
            Dictionary with token values
        """
        if isinstance(usage, dict):
            return {
                "prompt_tokens": usage.get("prompt_tokens"),
                "completion_tokens": usage.get("completion_tokens"),
                "total_tokens": usage.get("total_tokens"),
            }
        return {
            "prompt_tokens": getattr(usage, 'prompt_tokens', None),
            "completion_tokens": getattr(usage, 'completion_tokens', None),
            "total_tokens": getattr(usage, 'total_tokens', None),
        }

    @staticmethod
    def _log_token_usage_info(token_usage: Dict[str, Any]) -> None:
        """
        Log token usage information.

        Args:
            token_usage: Token usage dictionary
        """
        output_tokens = token_usage.get("completion_tokens")
        if output_tokens is not None:
            log_message = f"Output tokens: {output_tokens}"
        else:
            log_message = "Output tokens not available"
        logger.info(log_message)

    @staticmethod
    def get_token_usage_from_response(chat_response) -> Dict[str, Any]:
        """
        Extract token usage from chat response.

        Args:
            chat_response: OCI chat response object

        Returns:
            Dictionary with token usage information
        """
        try:
            response_data = chat_response.data
            usage = OCIModel._extract_usage_from_response_data(response_data)

            if not usage:
                return {}

            token_usage = OCIModel._extract_token_values_from_usage(usage)
            OCIModel._log_token_usage_info(token_usage)
            return token_usage
        except Exception as e:
            logger.info(f"Could not extract token usage: {e}")
            return {}

    def _format_oci_response(
        self,
        chat_response,
        start_time: float,
        end_time: float,
        validate_empty: bool = True,
    ) -> Dict[str, Any]:
        """
        Format OCI response with data, token usage, and timing.

        Similar to BedrockModel._format_bedrock_response().

        Args:
            chat_response: OCI chat response object
            start_time: Start time for calculating response time
            end_time: End time for calculating response time
            validate_empty: Whether to validate for empty response

        Returns:
            dict: Formatted response dictionary with cleaned JSON
        """
        raw_text = OCIModel._extract_text_from_response(chat_response)

        # Validate empty response
        empty_error = OCIModel._validate_empty_response(raw_text, validate_empty)
        if empty_error:
            return empty_error

        logger.info("Cleaning from chat response")
        parse_result = self.clean_and_parse_json(raw_text)

        # Check for parsing errors
        if "error" in parse_result:
            return parse_result

        logger.info(parse_result)

        # Extract token usage
        token_usage = self.get_token_usage_from_response(chat_response)

        return {
            "data": parse_result["cleaned_json"],
            "token_usage": token_usage,
            "response_time_seconds": round(end_time - start_time, 2),
        }

    def infer_with_images(
        self,
        images: List[Image.Image],
        prompt: str,
        max_tokens: int = None,
        temperature: float = 0.2,
        frequency_penalty: float = 0,
        presence_penalty: float = 0,
        top_p: float = 0.75
    ) -> Dict[str, Any]:
        """
        Run inference on pre-converted images (PIL Image objects).

        This follows the same pattern as BedrockModel.infer_with_images() for consistency.
        The function processes PIL Images, encodes them to base64, and sends them to OCI.

        Args:
            images: List of PIL Image objects
            prompt: Prompt text
            max_tokens: Maximum OUTPUT tokens (completion tokens) in the response, NOT total tokens.
                       Uses self.max_tokens (default: 4096) if not provided.
                       If responses are being cut off, increase this value.
            temperature: Sampling temperature
            frequency_penalty: Frequency penalty
            presence_penalty: Presence penalty
            top_p: Top-p sampling parameter

        Returns:
            dict: Model response with data, response_time_seconds, or error
        """
        logger.info("Running OCI Generative AI inference with images")

        if not images:
            return {"error": "No images provided"}

        if max_tokens is None:
            max_tokens = self.max_tokens

        logger.info(f"Processing {len(images)} images one by one")
        all_responses = []
        total_start_time = time.time()

        # Process each image individually
        for page_num, image in enumerate(images, start=1):
            logger.info(f"\n--- Processing image {page_num}/{len(images)} ---")
            buffer = None
            try:
                # Encode image to base64
                buffer = BytesIO()
                image.save(buffer, format="JPEG")
                buffer.seek(0)
                image_bytes = buffer.getvalue()
                image_base64 = base64.b64encode(image_bytes).decode()
                logger.info(f"Image {page_num} encoded (size: {len(image_bytes)} bytes)")

                # Create messages for this single image
                content_list = []
                text_content = oci.generative_ai_inference.models.TextContent()
                text_content.text = prompt
                content_list.append(text_content)

                messages = []
                # Add prompt message
                prompt_message = oci.generative_ai_inference.models.Message()
                prompt_message.role = "USER"
                prompt_message.content = content_list
                messages.append(prompt_message)

                # Add image message
                image_content = oci.generative_ai_inference.models.ImageContent()
                given_image_url = oci.generative_ai_inference.models.ImageUrl()
                given_image_url.url = f"data:image/png;base64,{image_base64}"
                image_content.image_url = given_image_url

                image_message = oci.generative_ai_inference.models.Message()
                image_message.role = "USER"
                image_message.content = [image_content]
                messages.append(image_message)

                # Create chat request for this image
                chat_request = oci.generative_ai_inference.models.GenericChatRequest()
                chat_request.api_format = oci.generative_ai_inference.models.BaseChatRequest.API_FORMAT_GENERIC
                chat_request.messages = messages
                chat_request.max_tokens = max_tokens
                chat_request.temperature = temperature
                chat_request.frequency_penalty = frequency_penalty
                chat_request.presence_penalty = presence_penalty
                chat_request.top_p = top_p

                # Set serving mode
                chat_detail = oci.generative_ai_inference.models.ChatDetails()
                chat_detail.serving_mode = oci.generative_ai_inference.models.OnDemandServingMode(
                    model_id=self.model_id
                )
                chat_detail.chat_request = chat_request
                chat_detail.compartment_id = self.compartment_id

                # Call OCI API for this image
                start_time = time.time()
                chat_response = self.client.chat(chat_detail)
                end_time = time.time()

                # Clean and store response for this image
                formatted_response = self._format_oci_response(
                    chat_response, start_time, end_time, validate_empty=True
                )
                all_responses.append(formatted_response)

            except Exception as e:
                logger.info(f"Failed to process image {page_num}: {e}")
                traceback.logger.info_exc()
                all_responses.append({})
            finally:
                # Cleanup buffer for this image
                if buffer and not buffer.closed:
                    buffer.close()

        total_end_time = time.time()

        # Combine all responses
        combined_data = {}
        for idx, response in enumerate(all_responses, start=1):
            if response:
                combined_data[f"page_{idx}"] = response

        with open("output.json", "w", encoding="utf-8") as f:
            json.dump(combined_data, f, indent=4, ensure_ascii=False)

        logger.info(combined_data)
        return {
            "data": combined_data,
            "response_time_seconds": round(total_end_time - total_start_time, 2)
        }
