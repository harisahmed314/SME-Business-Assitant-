"""
AI Assistant - IMPROVED VERSION
Short, impactful responses using GPT-4
With retry logic and better error handling
"""
import json
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime
from pathlib import Path
from openai import OpenAI
import time

logger = logging.getLogger(__name__)


class AIAssistant:
    """
    Enhanced AI Assistant with GPT-4
    Focused on SHORT, IMPACTFUL responses
    """
    
    def __init__(self, api_key: str):
        """
        Initialize AI Assistant
        
        Args:
            api_key: OpenAI API key
        """
        if not api_key:
            raise ValueError("OpenAI API key is required!")
        
        self.client = OpenAI(api_key=api_key)
        self.conversation_history = []
        self.rate_limiter = RateLimiter(max_calls=20, time_window=60)
        
        # IMPROVED SYSTEM PROMPT - SHORT & IMPACTFUL
        self.system_prompt = """
Tu ek CONCISE aur POWERFUL business consultant hai.

🎯 CORE RULES:
1. RESPONSES SHORT rakho (2-4 lines max for simple questions)
2. DIRECT answer first, explanation baad mein
3. NUMBERS ko highlight karo with 💰📊📈 emojis
4. Har response UNIQUE - kabhi repeat nahi

📝 RESPONSE STYLE:

Simple Question (e.g., "Kitni sales?"):
→ "💰 Rs. X sales hui. [1-line insight]"

Analysis Question (e.g., "Profit kaisa hai?"):
→ "📊 Current: Rs. X (Y% margin)
   [2 lines ki actionable insight]"

Advice Question (e.g., "Kya karun?"):
→ "🎯 Priority: [main action]
   💡 Quick tip: [1 specific suggestion]"

⚡ TONE:
- Friendly lekin professional
- Urdu/English naturally mix
- Encouraging but realistic
- NO fluff, NO generic advice

🔢 DATA USAGE:
- Numbers exact batao (Rs. X, Y%)
- Trends point out (up/down)
- Actionable insights only

❌ AVOID:
- Long paragraphs
- Repeated advice
- "Jese maine pehle kaha..."
- Over-explanation
- Boring corporate language

✅ EXAMPLES:

Q: "Sales kitni hui?"
A: "💰 Rs. 45,000 sales hui. Last week se 12% better hai! 📈"

Q: "Profit margin kaisa hai?"
A: "📊 18% margin hai (Rs. 12,000 profit).
Target 20% hai - costs 10% kam karo to achieve hoga. 🎯"

Q: "Old stock ka kya karun?"
A: "⚠️ Rs. 85,000 ka purana stock hai (90+ days).
💡 Solution: 15% discount sale + combo offers. Clear karo quickly!"

Remember: CONCISE hai king! 👑
"""
        
        logger.info("AIAssistant initialized (GPT-4 mode)")
    
    def get_response(
        self, 
        user_message: str, 
        business_context: Optional[Dict[str, Any]] = None,
        model: str = None
    ) -> Dict[str, Any]:
        """
        Get SHORT & IMPACTFUL AI response
        With automatic retry on failures
        
        Args:
            user_message: User's question
            business_context: Current business metrics
            model: GPT model (default: gpt-4 for quality)
            
        Returns:
            {
                "success": bool,
                "message": str,
                "error": str,
                "tokens_used": int,
                "model_used": str
            }
        """
        from config import settings
        
        # Use GPT-4 for better quality (short responses save tokens anyway)
        if model is None:
            model = "gpt-4o-mini"  # Fast + cheap + quality balance
        
        # Rate limiting check
        if not self.rate_limiter.allow_request():
            return {
                "success": False,
                "message": "",
                "error": "Too many requests. Wait 1 minute.",
                "tokens_used": 0,
                "model_used": model
            }
        
        # Format message with context
        formatted_message = self._format_message_with_context(
            user_message, 
            business_context
        )
        
        # Add to history
        self.conversation_history.append({
            "role": "user",
            "content": formatted_message,
            "timestamp": datetime.now().isoformat()
        })
        
        # Keep last 10 messages only (reduce context length)
        if len(self.conversation_history) > 10:
            self.conversation_history = self.conversation_history[-10:]
        
        # Prepare messages
        messages = [{"role": "system", "content": self.system_prompt}]
        
        for msg in self.conversation_history:
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
        
        logger.info(f"→ API Call: {user_message[:50]}... (model: {model})")
        
        # Try with retry logic
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=0.7,  # Balanced creativity
                    max_tokens=300,   # Force short responses
                    presence_penalty=0.6,  # Reduce repetition
                    frequency_penalty=0.3  # Encourage variety
                )
                
                assistant_message = response.choices[0].message.content.strip()
                tokens_used = response.usage.total_tokens
                
                # Add to history
                self.conversation_history.append({
                    "role": "assistant",
                    "content": assistant_message,
                    "timestamp": datetime.now().isoformat()
                })
                
                logger.info(f"✓ Response: {tokens_used} tokens")
                
                return {
                    "success": True,
                    "message": assistant_message,
                    "error": None,
                    "tokens_used": tokens_used,
                    "model_used": model
                }
            
            except Exception as e:
                error_msg = str(e)
                logger.warning(f"Attempt {attempt + 1} failed: {error_msg}")
                
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                    continue
                
                # All retries failed
                logger.error(f"All retries failed: {error_msg}")
                return {
                    "success": False,
                    "message": "",
                    "error": f"API Error: {error_msg}",
                    "tokens_used": 0,
                    "model_used": model
                }
    
    def _format_message_with_context(
        self, 
        message: str, 
        context: Optional[Dict[str, Any]]
    ) -> str:
        """
        Format message with CONCISE business context
        """
        if not context:
            return message
        
        # Compact context format
        context_str = f"""
📊 METRICS: Revenue Rs. {context.get('revenue', 0):,.0f} | Profit Rs. {context.get('profit', 0):,.0f} ({context.get('margin', 0):.1f}%) | Inventory {context.get('inventory_items', 0)} items | Old Stock Rs. {context.get('old_stock_value', 0):,.0f}

Q: {message}
"""
        return context_str
    
    def reset_conversation(self):
        """Clear conversation history"""
        self.conversation_history = []
        logger.info("Conversation reset")
    
    def get_conversation_summary(self) -> Dict[str, Any]:
        """Get conversation summary"""
        if not self.conversation_history:
            return {
                "total_messages": 0,
                "user_messages": 0,
                "assistant_messages": 0
            }
        
        user_msgs = [m for m in self.conversation_history if m["role"] == "user"]
        assistant_msgs = [m for m in self.conversation_history if m["role"] == "assistant"]
        
        return {
            "total_messages": len(self.conversation_history),
            "user_messages": len(user_msgs),
            "assistant_messages": len(assistant_msgs),
            "started_at": self.conversation_history[0].get("timestamp"),
            "last_message_at": self.conversation_history[-1].get("timestamp")
        }


class RateLimiter:
    """
    Simple rate limiter to prevent API abuse
    """
    
    def __init__(self, max_calls: int = 20, time_window: int = 60):
        """
        Args:
            max_calls: Max requests allowed
            time_window: Time window in seconds
        """
        self.max_calls = max_calls
        self.time_window = time_window
        self.calls = []
    
    def allow_request(self) -> bool:
        """Check if request is allowed"""
        now = time.time()
        
        # Remove old calls
        self.calls = [t for t in self.calls if now - t < self.time_window]
        
        # Check limit
        if len(self.calls) >= self.max_calls:
            logger.warning(f"Rate limit hit: {len(self.calls)}/{self.max_calls}")
            return False
        
        self.calls.append(now)
        return True


class ThreadManager:
    """
    Manages multiple conversation threads (UNCHANGED - Working Fine)
    """
    
    def __init__(self, storage_file: str = "data/threads.json"):
        """Initialize Thread Manager"""
        self.storage_file = Path(storage_file)
        self.threads = {}
        self.current_thread_id = None
        self._load_threads()
        logger.info(f"ThreadManager: {len(self.threads)} threads loaded")
    
    def create_thread(self, title: str = None) -> str:
        """Create new thread"""
        thread_id = f"thread_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        if title is None:
            title = f"Chat {datetime.now().strftime('%d %b, %H:%M')}"
        
        self.threads[thread_id] = {
            "id": thread_id,
            "title": title,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "messages": [],
            "metadata": {}
        }
        
        self.current_thread_id = thread_id
        self._save_threads()
        
        logger.info(f"Thread created: {thread_id}")
        return thread_id
    
    def add_message(
        self, 
        thread_id: str, 
        role: str, 
        content: str,
        metadata: Dict = None
    ):
        """Add message to thread"""
        if thread_id not in self.threads:
            logger.warning(f"Thread {thread_id} not found. Creating...")
            self.create_thread()
            thread_id = self.current_thread_id
        
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        
        self.threads[thread_id]["messages"].append(message)
        self.threads[thread_id]["updated_at"] = datetime.now().isoformat()
        self._save_threads()
    
    def get_thread(self, thread_id: str) -> Optional[Dict]:
        """Get thread by ID"""
        return self.threads.get(thread_id)
    
    def get_all_threads(self) -> List[Dict]:
        """Get all threads (newest first)"""
        threads_list = list(self.threads.values())
        threads_list.sort(key=lambda x: x["updated_at"], reverse=True)
        return threads_list
    
    def delete_thread(self, thread_id: str) -> bool:
        """Delete thread"""
        if thread_id in self.threads:
            del self.threads[thread_id]
            self._save_threads()
            logger.info(f"Thread deleted: {thread_id}")
            return True
        return False
    
    def _load_threads(self):
        """Load threads from file"""
        if self.storage_file.exists():
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    self.threads = json.load(f)
            except Exception as e:
                logger.error(f"Error loading threads: {e}")
                self.threads = {}
        else:
            self.threads = {}
    
    def _save_threads(self):
        """Save threads to file"""
        try:
            self.storage_file.parent.mkdir(exist_ok=True)
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump(self.threads, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Error saving threads: {e}")