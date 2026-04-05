"""
JSON Data Extractor
Extracts structured business data from natural language input
Converts voice/text to standardized JSON format
"""
import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime
from openai import OpenAI

logger = logging.getLogger(__name__)


class StructuredDataExtractor:
    """
    Extracts structured business data from conversational input
    Converts natural language to JSON schema
    """
    
    def __init__(self, api_key: str):
        """
        Initialize Data Extractor
        
        Args:
            api_key: OpenAI API key
        """
        if not api_key:
            raise ValueError("OpenAI API key is required!")
        
        self.client = OpenAI(api_key=api_key)
        
        # JSON Schema definitions
        self.schemas = {
            "sale": {
                "type": "sale",
                "amount": 0.0,
                "item": "",
                "quantity": 1,
                "customer": "",
                "date": "",
                "payment_method": "cash"
            },
            "expense": {
                "type": "expense",
                "amount": 0.0,
                "category": "",
                "description": "",
                "vendor": "",
                "date": "",
                "payment_method": "cash"
            },
            "inventory": {
                "type": "inventory",
                "item": "",
                "quantity": 0,
                "unit_cost": 0.0,
                "total_cost": 0.0,
                "action": "purchase",  # purchase or sale
                "date": ""
            }
        }
        
        logger.info("StructuredDataExtractor initialized")
    
    def extract_data(self, user_input: str) -> Dict[str, Any]:
        """
        Extract structured data from natural language
        
        Args:
            user_input: User's voice/text input
            
        Returns:
            {
                "success": bool,
                "data_type": "sale|expense|inventory|query",
                "extracted_data": {...},
                "confidence": float,
                "error": str
            }
        """
        try:
            logger.info(f"Extracting data from: '{user_input[:50]}...'")
            
            # Create extraction prompt
            prompt = self._build_extraction_prompt(user_input)
            
            # Call GPT-4 for extraction
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a data extraction expert. Extract business transaction data and return ONLY valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,  # Low temperature for consistency
                max_tokens=300
            )
            
            # Parse response
            raw_response = response.choices[0].message.content.strip()
            logger.debug(f"Raw GPT response: {raw_response}")
            
            # Clean and parse JSON
            json_data = self._parse_json_response(raw_response)
            
            # Validate extracted data
            validated_data = self._validate_data(json_data)
            
            logger.info(f"✅ Extracted: {validated_data['data_type']}")
            
            return {
                "success": True,
                "data_type": validated_data["data_type"],
                "extracted_data": validated_data["data"],
                "confidence": validated_data["confidence"],
                "error": None
            }
        
        except Exception as e:
            error_msg = f"Data extraction failed: {str(e)}"
            logger.error(error_msg)
            return {
                "success": False,
                "data_type": "unknown",
                "extracted_data": {},
                "confidence": 0.0,
                "error": error_msg
            }
    
    def _build_extraction_prompt(self, user_input: str) -> str:
        """Build prompt for data extraction"""
        
        current_date = datetime.now().strftime("%Y-%m-%d")
        
        prompt = f"""
Extract business transaction data from this input: "{user_input}"

Current date: {current_date}

INSTRUCTIONS:
1. Identify if this is a SALE, EXPENSE, INVENTORY, or QUERY
2. Extract ALL relevant data fields
3. Return ONLY valid JSON, no explanations
4. Use the exact schema below
5. If date not mentioned, use current date
6. Convert amounts to numbers (remove "Rs", commas)
7. Handle Urdu/English mixed input

SCHEMAS:

SALE:
{{
  "data_type": "sale",
  "amount": <number>,
  "item": "<product name>",
  "quantity": <number>,
  "customer": "<name or empty>",
  "date": "YYYY-MM-DD",
  "payment_method": "cash|card|online",
  "confidence": <0.0-1.0>
}}

EXPENSE:
{{
  "data_type": "expense",
  "amount": <number>,
  "category": "<rent|utilities|supplies|salary|other>",
  "description": "<what was purchased>",
  "vendor": "<supplier name or empty>",
  "date": "YYYY-MM-DD",
  "payment_method": "cash|card|online",
  "confidence": <0.0-1.0>
}}

INVENTORY:
{{
  "data_type": "inventory",
  "item": "<product name>",
  "quantity": <number>,
  "unit_cost": <number>,
  "total_cost": <number>,
  "action": "purchase|sale|adjustment",
  "date": "YYYY-MM-DD",
  "confidence": <0.0-1.0>
}}

QUERY (if asking question):
{{
  "data_type": "query",
  "intent": "<what user wants to know>",
  "confidence": <0.0-1.0>
}}

EXAMPLES:

Input: "Aaj 5000 rupay ki sales hui, customer ka naam Ali tha"
Output: {{"data_type": "sale", "amount": 5000, "item": "", "quantity": 1, "customer": "Ali", "date": "{current_date}", "payment_method": "cash", "confidence": 0.9}}

Input: "Bijli ka bill 3000 rupay diya"
Output: {{"data_type": "expense", "amount": 3000, "category": "utilities", "description": "Electricity bill", "vendor": "", "date": "{current_date}", "payment_method": "cash", "confidence": 0.95}}

Input: "10 cartons soap khareed liye, har carton 500 rupay"
Output: {{"data_type": "inventory", "item": "Soap", "quantity": 10, "unit_cost": 500, "total_cost": 5000, "action": "purchase", "date": "{current_date}", "confidence": 0.9}}

Input: "Kitni sales hui aaj?"
Output: {{"data_type": "query", "intent": "get_daily_sales", "confidence": 1.0}}

NOW EXTRACT FROM: "{user_input}"

Return ONLY JSON:
"""
        return prompt
    
    def _parse_json_response(self, raw_response: str) -> Dict[str, Any]:
        """Parse and clean JSON from GPT response"""
        
        # Remove markdown code blocks if present
        cleaned = raw_response.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        
        cleaned = cleaned.strip()
        
        # Parse JSON
        try:
            json_data = json.loads(cleaned)
            return json_data
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}")
            logger.error(f"Raw response: {raw_response}")
            raise ValueError(f"Invalid JSON response: {str(e)}")
    
    def _validate_data(self, json_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and normalize extracted data"""
        
        data_type = json_data.get("data_type", "unknown")
        confidence = json_data.get("confidence", 0.5)
        
        # Validate data_type
        if data_type not in ["sale", "expense", "inventory", "query"]:
            raise ValueError(f"Invalid data_type: {data_type}")
        
        # Get schema template
        if data_type == "query":
            validated = {
                "data_type": "query",
                "intent": json_data.get("intent", "unknown"),
                "confidence": confidence
            }
        else:
            schema = self.schemas.get(data_type, {}).copy()
            
            # Fill schema with extracted data
            for key in schema.keys():
                if key in json_data:
                    schema[key] = json_data[key]
            
            # Ensure date is valid
            if "date" in schema and not schema["date"]:
                schema["date"] = datetime.now().strftime("%Y-%m-%d")
            
            validated = {
                "data_type": data_type,
                "data": schema,
                "confidence": confidence
            }
        
        return validated
    
    def extract_batch(self, user_inputs: list) -> list:
        """
        Extract data from multiple inputs
        
        Args:
            user_inputs: List of user messages
            
        Returns:
            List of extraction results
        """
        results = []
        for input_text in user_inputs:
            result = self.extract_data(input_text)
            results.append(result)
        
        return results
    
    def get_schema_template(self, data_type: str) -> Dict[str, Any]:
        """Get empty schema template for a data type"""
        return self.schemas.get(data_type, {}).copy()


# Example usage and testing
if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    
    # Initialize extractor
    api_key = os.getenv("OPENAI_API_KEY")
    extractor = StructuredDataExtractor(api_key)
    
    # Test cases
    test_inputs = [
        "Aaj 5000 rupay ki sales hui",
        "Bijli ka bill 3000 diya",
        "10 cartons soap khareed liye, 500 rupay each",
        "Kitni sales hui is hafte?",
        "Customer Ali ne 2500 ka saman liya, cash mein",
        "Rent 25000 diya landlord ko"
    ]
    
    print("\n" + "="*60)
    print("TESTING STRUCTURED DATA EXTRACTION")
    print("="*60 + "\n")
    
    for i, test_input in enumerate(test_inputs, 1):
        print(f"\n{i}. Input: '{test_input}'")
        print("-" * 60)
        
        result = extractor.extract_data(test_input)
        
        if result["success"]:
            print(f"✅ Type: {result['data_type']}")
            print(f"   Confidence: {result['confidence']:.2f}")
            print(f"   Data: {json.dumps(result['extracted_data'], indent=2)}")
        else:
            print(f"❌ Error: {result['error']}")
    
    print("\n" + "="*60 + "\n")
