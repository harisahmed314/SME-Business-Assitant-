"""
SME AI Business Assistant
Main Streamlit Application with OpenAI Integration
"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import pandas as pd
import tempfile
from pathlib import Path
import logging

# Import local modules
from data_processor import BusinessDataProcessor
from voice_agent import RealtimeVoiceAgent
from ai_assistant import AIAssistant, ThreadManager
from config import settings

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Page config
st.set_page_config(
    page_title="SME AI Business Assistant",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.8rem;
        font-weight: bold;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .chat-message {
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        color: #000000 !important;   /* FORCE BLACK TEXT */    
    }
    .chat-user {
        background-color: #e3f2fd;
        border-left: 4px solid #2196f3;
    }
    .chat-assistant {
        background-color: #f1f8e9;
        border-left: 4px solid #4caf50;
    }
    .thread-item {
        padding: 0.8rem;
        border-radius: 8px;
        margin: 0.3rem 0;
        cursor: pointer;
        transition: all 0.2s;
        border: 1px solid #e0e0e0;
    }
    .thread-item:hover {
        background-color: #f5f5f5;
        transform: translateX(5px);
    }
    .thread-active {
        background-color: #e3f2fd;
        border-left: 4px solid #2196f3;
    }
    .stButton>button {
        width: 100%;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border-radius: 8px;
        padding: 0.6rem 1rem;
        font-weight: bold;
        border: none;
        transition: all 0.3s;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
    }
    .insight-box {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        padding: 1rem;
        border-radius: 8px;
        color: white;
        margin: 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
def init_session_state():
    """Initialize all session state variables"""
    
    # Data Processor
    if 'data_processor' not in st.session_state:
        st.session_state.data_processor = BusinessDataProcessor()
    
    # AI Assistant
    if 'ai_assistant' not in st.session_state:
        try:
            settings.validate()
            st.session_state.ai_assistant = AIAssistant(settings.OPENAI_API_KEY)
        except Exception as e:
            logger.error(f"Failed to initialize AI Assistant: {e}")
            st.session_state.ai_assistant = None
            st.session_state.init_error = str(e)
    
    # Thread Manager
    if 'thread_manager' not in st.session_state:
        st.session_state.thread_manager = ThreadManager(settings.THREAD_STORAGE_FILE)
    
    # Voice Agent
    if 'voice_agent' not in st.session_state:
        try:
            st.session_state.voice_agent = RealtimeVoiceAgent()
        except Exception as e:
            logger.error(f"Failed to initialize Voice Agent: {e}")
            st.session_state.voice_agent = None
    
    # Current thread
    if 'current_thread_id' not in st.session_state:
        # Create initial thread
        thread_id = st.session_state.thread_manager.create_thread("New Conversation")
        st.session_state.current_thread_id = thread_id
    
    # UI state
    if 'selected_period' not in st.session_state:
        st.session_state.selected_period = "All Time"

# Initialize
init_session_state()

# Header
st.markdown('<div class="main-header">🚀 SME AI Business Assistant</div>', unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #666; font-size: 1.1rem;'>AI-powered business intelligence • Voice + Text • OpenAI GPT-4</p>", unsafe_allow_html=True)

# Check for initialization errors
if hasattr(st.session_state, 'init_error'):
    st.error(f"⚠️ Initialization Error: {st.session_state.init_error}")
    st.info("💡 **Solution:** Create a `.env` file and add: `OPENAI_API_KEY=your_api_key_here`")
    st.stop()

# Sidebar
with st.sidebar:
    st.header("⚙️ Settings")
    
    # API Status
    st.subheader("📡 API Status")
    if settings.OPENAI_API_KEY:
        st.success(f"✅ OpenAI Connected")
        st.caption(f"Model: {settings.OPENAI_MODEL}")
    else:
        st.error("❌ OpenAI API Not Set")
        st.info("Add OPENAI_API_KEY to .env file")
    
    st.divider()
    
    # Time Period Selector
    st.subheader("📅 Analysis Period")
    time_period = st.selectbox(
        "Period:",
        ["All Time", "Last 7 Days", "Last 30 Days", "Last 90 Days"],
        key="period_selector"
    )
    
    days_map = {
        "All Time": None,
        "Last 7 Days": 7,
        "Last 30 Days": 30,
        "Last 90 Days": 90
    }
    selected_days = days_map[time_period]
    st.session_state.selected_period = time_period
    
    st.divider()
    
    # Thread Management
    st.subheader("💬 Conversation Threads")
    
    # New Thread Button
    if st.button("➕ New Conversation"):
        thread_id = st.session_state.thread_manager.create_thread()
        st.session_state.current_thread_id = thread_id
        if st.session_state.ai_assistant:
            st.session_state.ai_assistant.reset_conversation()
        st.rerun()
    
    # List all threads
    all_threads = st.session_state.thread_manager.get_all_threads()
    
    if all_threads:
        st.caption(f"Total: {len(all_threads)} threads")
        
        for thread in all_threads[:10]:  # Show last 10
            thread_id = thread['id']
            is_active = thread_id == st.session_state.current_thread_id
            
            # Thread display
            msg_count = len(thread.get('messages', []))
            created = datetime.fromisoformat(thread['created_at'])
            time_str = created.strftime("%d %b, %H:%M")
            
            col1, col2 = st.columns([4, 1])
            
            with col1:
                if st.button(
                    f"{'🟢' if is_active else '⚪'} {thread['title'][:25]}",
                    key=f"thread_{thread_id}",
                    use_container_width=True
                ):
                    st.session_state.current_thread_id = thread_id
                    st.rerun()
            
            with col2:
                if st.button("🗑️", key=f"del_{thread_id}"):
                    st.session_state.thread_manager.delete_thread(thread_id)
                    if thread_id == st.session_state.current_thread_id:
                        new_thread = st.session_state.thread_manager.create_thread()
                        st.session_state.current_thread_id = new_thread
                    st.rerun()
            
            st.caption(f"💬 {msg_count} msgs • {time_str}")
    
    st.divider()
    
    # Refresh Data
    if st.button("🔄 Refresh Data"):
        st.session_state.data_processor = BusinessDataProcessor()
        st.success("✅ Data refreshed!")
        st.rerun()

# Main Content
processor = st.session_state.data_processor

# Calculate metrics
revenue = processor.get_total_revenue(selected_days)
profit = processor.get_total_profit(selected_days)
margin = processor.get_profit_margin(selected_days)
inventory_summary = processor.get_inventory_summary()

# Tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Dashboard", 
    "💬 AI Chat", 
    "🎤 Voice Assistant", 
    "📈 Detailed Analytics"
])

# ==================== TAB 1: DASHBOARD ====================
with tab1:
    st.subheader("📊 Business Overview")
    
    # Key Metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "💰 Revenue", 
            f"Rs. {revenue:,.0f}",
            help="Total sales revenue"
        )
    
    with col2:
        st.metric(
            "📈 Profit", 
            f"Rs. {profit:,.0f}",
            delta=f"{margin:.1f}% margin",
            help="Total profit after costs"
        )
    
    with col3:
        target_margin = settings.PROFIT_MARGIN_TARGET * 100
        delta_margin = margin - target_margin
        st.metric(
            "📊 Margin", 
            f"{margin:.1f}%",
            delta=f"{delta_margin:+.1f}% vs target",
            delta_color="normal" if delta_margin >= 0 else "inverse",
            help=f"Target: {target_margin}%"
        )
    
    with col4:
        st.metric(
            "📦 Inventory", 
            f"{inventory_summary['total_items']:,}",
            delta=f"Rs. {inventory_summary['total_value']:,.0f}",
            help="Total items in stock"
        )
    
    st.divider()
    
    # Charts
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 🔥 Top Selling Items")
        top_items = processor.get_top_selling_items(5)
        
        if top_items:
            items_df = pd.DataFrame(top_items).T.reset_index()
            items_df.columns = ['Item', 'Quantity', 'Revenue']
            
            fig = px.bar(
                items_df, 
                x='Item', 
                y='Quantity',
                color='Revenue',
                title='Top 5 Products by Sales Volume',
                color_continuous_scale='Viridis',
                text='Quantity'
            )
            fig.update_traces(texttemplate='%{text:.0f}', textposition='outside')
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("📭 No sales data available")
    
    with col2:
        st.markdown("### ⏰ Inventory Age")
        
        if processor.inventory_df is not None and 'age' in processor.inventory_df.columns:
            age_bins = [0, 30, 60, 90, 180, 365, 999]
            age_labels = ['0-30d', '31-60d', '61-90d', '91-180d', '181-365d', '365d+']
            
            processor.inventory_df['age_group'] = pd.cut(
                processor.inventory_df['age'], 
                bins=age_bins, 
                labels=age_labels
            )
            
            age_dist = processor.inventory_df['age_group'].value_counts().sort_index()
            
            fig = px.pie(
                values=age_dist.values,
                names=age_dist.index,
                title='Stock Age Distribution',
                color_discrete_sequence=px.colors.sequential.RdBu
            )
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("📭 No inventory data available")
    
    st.divider()
    
    # Quick Insights
    st.markdown("### 💡 Quick Insights")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if margin < settings.PROFIT_MARGIN_TARGET * 100:
            st.markdown("""
            <div class="insight-box">
                ⚠️ <strong>Low Profit Margin</strong><br>
                Target se kam hai. Cost optimization ki zaroorat hai.
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="insight-box" style="background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);">
                ✅ <strong>Healthy Margins</strong><br>
                Profit margin target se upar hai!
            </div>
            """, unsafe_allow_html=True)
    
    with col2:
        old_stock_pct = (inventory_summary['old_stock_items'] / max(inventory_summary['total_items'], 1)) * 100
        
        if old_stock_pct > 20:
            st.markdown(f"""
            <div class="insight-box">
                ⏰ <strong>Old Inventory Alert</strong><br>
                {old_stock_pct:.0f}% stock 90+ days purani hai
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="insight-box" style="background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);">
                ✅ <strong>Fresh Stock</strong><br>
                Inventory rotation achha hai!
            </div>
            """, unsafe_allow_html=True)
    
    with col3:
        if revenue > 0:
            st.markdown(f"""
            <div class="insight-box" style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);">
                💰 <strong>Revenue Status</strong><br>
                Rs. {revenue:,.0f} earned
            </div>
            """, unsafe_allow_html=True)

# ==================== TAB 2: AI CHAT ====================
with tab2:
    st.subheader("💬 AI Business Consultant")
    
    if not st.session_state.ai_assistant:
        st.error("❌ AI Assistant not available. Please configure OpenAI API key.")
    else:
        col1, col2 = st.columns([2, 1])
        
        with col2:
            st.markdown("### 💡 Example Questions")
            st.info("""
            **Business Analysis:**
            - Is mahine kitni kamai hui?
            - Profit margin kaisay improve karun?
            - Konsi items zyada bik rahi hain?
            
            **Inventory:**
            - Purani stock ka kya karun?
            - Low stock items konsi hain?
            
            **Strategy:**
            - Growth ke liye tips?
            - Cost kaise kam karun?
            """)
        
        with col1:
            # Current thread messages
            current_thread = st.session_state.thread_manager.get_thread(
                st.session_state.current_thread_id
            )
            
            if current_thread:
                messages = current_thread.get('messages', [])
                
                # Display chat history
                if messages:
                    st.markdown("### 📝 Conversation")
                    
                    for msg in messages:
                        role = msg['role']
                        content = msg['content']
                        timestamp = datetime.fromisoformat(msg['timestamp']).strftime("%H:%M")
                        
                        if role == 'user':
                            st.markdown(f"""
                            <div class="chat-message chat-user">
                                <small style="color: #666;">{timestamp}</small><br>
                                <strong>🧑 You:</strong> {content.split('USER QUESTION:')[-1] if 'USER QUESTION:' in content else content}
                            </div>
                            """, unsafe_allow_html=True)
                        else:
                            st.markdown(f"""
                            <div class="chat-message chat-assistant">
                                <small style="color: #666;">{timestamp}</small><br>
                                <strong>🤖 AI:</strong> {content}
                            </div>
                            """, unsafe_allow_html=True)
            
            st.divider()
            
            # Input area
            user_input = st.text_area(
                "Your message:",
                placeholder="Example: Is hafte ki sales kaisi rahi?",
                height=100,
                key="chat_input"
            )
            
            col_a, col_b = st.columns([3, 1])
            
            with col_a:
                send_btn = st.button("📤 Send Message", use_container_width=True)
            
            with col_b:
                clear_btn = st.button("🗑️ Clear", use_container_width=True)
            
            if clear_btn:
                thread_id = st.session_state.thread_manager.create_thread()
                st.session_state.current_thread_id = thread_id
                st.session_state.ai_assistant.reset_conversation()
                st.rerun()
            
            if send_btn and user_input.strip():
                with st.spinner("🤔 Thinking..."):
                    # Prepare context
                    context = {
                        'revenue': revenue,
                        'profit': profit,
                        'margin': margin,
                        'inventory_items': inventory_summary['total_items'],
                        'old_stock_value': inventory_summary['old_stock_value'],
                        'low_stock_count': len(processor.get_low_stock_items())
                    }
                    
                    # Get response
                    response = st.session_state.ai_assistant.get_response(
                        user_input,
                        context
                    )
                    
                    if response['success']:
                        # Add to thread
                        st.session_state.thread_manager.add_message(
                            st.session_state.current_thread_id,
                            'user',
                            user_input,
                            {'context': context}
                        )
                        
                        st.session_state.thread_manager.add_message(
                            st.session_state.current_thread_id,
                            'assistant',
                            response['message'],
                            {'tokens': response.get('tokens_used', 0)}
                        )
                        
                        st.rerun()
                    else:
                        st.error(f"❌ Error: {response['error']}")

# ==================== TAB 3: VOICE ASSISTANT (IMPROVED) ====================
# Replace lines 525-740 in your app.py with this section

with tab3:
    st.subheader("🎙️ Voice-Powered AI Assistant")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### 🎤 Audio Input Options")
        
        # Tabs for different input methods
        audio_tab1, audio_tab2 = st.tabs([
            "📤 Upload Audio File", 
            "🎙️ Record Audio (Optional)"
        ])
        
        # ========== TAB 1: UPLOAD AUDIO (PRIMARY METHOD) ==========
        with audio_tab1:
            st.info("👍 **Recommended:** Upload pre-recorded audio for best results!")
            
            audio_file = st.file_uploader(
                "Upload your audio file",
                type=['mp3', 'wav', 'm4a', 'ogg', 'webm', 'flac'],
                help="Supported: MP3, WAV, M4A, OGG, WebM, FLAC"
            )
            
            if audio_file:
                # Show audio player
                st.audio(audio_file, format=f"audio/{audio_file.name.split('.')[-1]}")
                
                # Transcribe button
                if st.button("🎯 Transcribe & Get AI Answer", use_container_width=True, key="upload_transcribe"):
                    with st.spinner("🎧 Processing audio..."):
                        import tempfile
                        
                        # Save to temp file
                        temp_path = Path(tempfile.gettempdir()) / f"upload_{audio_file.name}"
                        with open(temp_path, 'wb') as f:
                            f.write(audio_file.read())
                        
                        # Transcribe
                        result = st.session_state.voice_agent.transcribe_audio_file(
                            str(temp_path),
                            settings.SPEECH_LANGUAGE
                        )
                        
                        if result['success']:
                            transcription = result['text']
                            method = result.get('method', 'unknown')
                            
                            # Show transcription
                            st.success(f"✅ **Transcribed** ({method}): {transcription}")
                            
                            # Get business context
                            context = {
                                'revenue': revenue,
                                'profit': profit,
                                'margin': margin,
                                'inventory_items': inventory_summary['total_items'],
                                'old_stock_value': inventory_summary['old_stock_value'],
                                'low_stock_count': len(processor.get_low_stock_items())
                            }
                            
                            # Get AI response
                            if st.session_state.ai_assistant:
                                with st.spinner("🤔 Getting AI answer..."):
                                    ai_response = st.session_state.ai_assistant.get_response(
                                        transcription,
                                        context
                                    )
                                
                                if ai_response['success']:
                                    # Display response
                                    st.markdown(f"""
                                    <div class="chat-message chat-assistant">
                                        <strong>🤖 AI Answer:</strong><br>
                                        {ai_response['message']}
                                    </div>
                                    """, unsafe_allow_html=True)
                                    
                                    # Show token usage
                                    tokens = ai_response.get('tokens_used', 0)
                                    model = ai_response.get('model_used', 'unknown')
                                    st.caption(f"💡 Used {tokens} tokens • Model: {model}")
                                    
                                    # Save to thread
                                    st.session_state.thread_manager.add_message(
                                        st.session_state.current_thread_id,
                                        'user',
                                        transcription,
                                        {'type': 'voice-upload', 'method': method}
                                    )
                                    
                                    st.session_state.thread_manager.add_message(
                                        st.session_state.current_thread_id,
                                        'assistant',
                                        ai_response['message'],
                                        {'tokens': tokens, 'model': model}
                                    )
                                else:
                                    st.error(f"❌ AI Error: {ai_response['error']}")
                        else:
                            st.error(f"❌ Transcription failed: {result['error']}")
                        
                        # Cleanup
                        temp_path.unlink(missing_ok=True)
        
        # ========== TAB 2: REAL-TIME RECORDING (OPTIONAL) ==========
        with audio_tab2:
            try:
                from streamlit_audiorecorder import st_audiorec
                
                st.success("✅ **Real-time recording available!**")
                st.caption("Click button below to start/stop recording")
                
                # Audio recorder
                audio_bytes = st_audiorec()
                
                if audio_bytes:
                    st.audio(audio_bytes, format="audio/wav")
                    
                    if st.button("🎯 Get AI Response", use_container_width=True, key="realtime_btn"):
                        with st.spinner("🎧 Transcribing..."):
                            import tempfile
                            
                            # Save to temp file
                            temp_audio = Path(tempfile.gettempdir()) / "recorded_audio.wav"
                            with open(temp_audio, 'wb') as f:
                                f.write(audio_bytes)
                            
                            # Transcribe
                            result = st.session_state.voice_agent.transcribe_audio_file(
                                str(temp_audio),
                                settings.SPEECH_LANGUAGE
                            )
                            
                            if result['success']:
                                transcription = result['text']
                                method = result.get('method', 'unknown')
                                
                                st.success(f"✅ **You said** ({method}): {transcription}")
                                
                                # Get AI response
                                if st.session_state.ai_assistant:
                                    context = {
                                        'revenue': revenue,
                                        'profit': profit,
                                        'margin': margin,
                                        'inventory_items': inventory_summary['total_items'],
                                        'old_stock_value': inventory_summary['old_stock_value'],
                                        'low_stock_count': len(processor.get_low_stock_items())
                                    }
                                    
                                    with st.spinner("🤔 Getting answer..."):
                                        ai_response = st.session_state.ai_assistant.get_response(
                                            transcription,
                                            context
                                        )
                                    
                                    if ai_response['success']:
                                        st.markdown(f"""
                                        <div class="chat-message chat-assistant">
                                            <strong>🤖 AI Answer:</strong><br>
                                            {ai_response['message']}
                                        </div>
                                        """, unsafe_allow_html=True)
                                        
                                        # Save to thread
                                        st.session_state.thread_manager.add_message(
                                            st.session_state.current_thread_id,
                                            'user',
                                            transcription,
                                            {'type': 'voice-realtime', 'method': method}
                                        )
                                        
                                        st.session_state.thread_manager.add_message(
                                            st.session_state.current_thread_id,
                                            'assistant',
                                            ai_response['message'],
                                            {'tokens': ai_response.get('tokens_used', 0)}
                                        )
                                    else:
                                        st.error(f"❌ AI Error: {ai_response['error']}")
                            else:
                                st.error(f"❌ {result['error']}")
                            
                            # Cleanup
                            temp_audio.unlink(missing_ok=True)
            
            except ImportError:
                st.warning("📦 **Optional library not installed**")
                st.info("""
                Real-time recording library is optional. To enable:
                
                ```bash
                pip install streamlit-audiorecorder
                ```
                
                Then restart the app.
                
                **✅ No problem!** Use the **"Upload Audio File"** tab instead.
                It works great with Whisper API for best accuracy! 🎯
                """)
            
            except Exception as e:
                st.error(f"❌ Recording error: {str(e)}")
                st.info("💡 **Tip:** Use 'Upload Audio File' tab for best results!")
    
    with col2:
        st.markdown("### 💡 Voice Tips")
        
        st.success("""
        **✅ Best Practices:**
        
        🎤 **Recording Quality:**
        - Quiet environment
        - Speak clearly
        - Normal pace
        - Close to microphone
        
        📱 **File Upload:**
        - Use phone recorder app
        - Transfer file to computer
        - Upload here
        - Get instant answer!
        
        🗣️ **Language:**
        - Urdu (اردو)
        - Roman Urdu
        - English
        - Mix bhi chalega!
        """)
        
        st.info("""
        **📝 Sample Questions:**
        
        💰 Finance:
        - "Kitni sales hui?"
        - "Profit batao"
        - "Margin kaisa hai?"
        
        📦 Inventory:
        - "Old stock kitna hai?"
        - "Best items konsi hain?"
        - "Stock ki problem?"
        
        💡 Advice:
        - "Profit kaise badhau?"
        - "Cost kam kaise karun?"
        - "Kya focus karun?"
        """)
        
        # Show Whisper status
        if settings.USE_WHISPER and settings.OPENAI_API_KEY:
            st.success("🎯 **Whisper API Active**\n\nBest accuracy for Urdu!")
        else:
            st.warning("⚠️ Using Google SR\n\n(For better Urdu, enable Whisper in .env)")

# ==================== TAB 4: DETAILED ANALYTICS ====================
with tab4:
    st.subheader("📈 Detailed Business Analytics")
    
    # Sales Trend
    st.markdown("### 📊 Sales Trend (Last 30 Days)")
    trend_data = processor.get_sales_trend(30)
    
    if trend_data:
        trend_df = pd.DataFrame(trend_data)
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=trend_df['date'],
            y=trend_df['revenue'],
            mode='lines+markers',
            name='Revenue',
            line=dict(color='#667eea', width=3),
            fill='tonexty',
            fillcolor='rgba(102, 126, 234, 0.1)'
        ))
        
        fig.update_layout(
            title='Daily Revenue Performance',
            xaxis_title='Date',
            yaxis_title='Revenue (Rs.)',
            hovermode='x unified',
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("📭 No trend data available for selected period")
    
    st.divider()
    
    # Old Inventory & Top Items
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### ⏰ Old Inventory (90+ Days)")
        old_items = processor.get_old_inventory_items(90)
        
        if old_items:
            old_df = pd.DataFrame(old_items).T.reset_index()
            old_df.columns = ['Item', 'Total Cost', 'Avg Age', 'Count']
            old_df['Total Cost'] = old_df['Total Cost'].apply(lambda x: f"Rs. {x:,.0f}")
            old_df['Avg Age'] = old_df['Avg Age'].apply(lambda x: f"{x:.0f} days")
            
            st.dataframe(old_df, use_container_width=True, hide_index=True)
            
            st.warning(f"⚠️ **Action Required:** {len(old_items)} items are 90+ days old")
        else:
            st.success("✅ No old inventory! Great stock rotation.")
    
    with col2:
        st.markdown("### 🏆 Top Performers")
        top_10 = processor.get_top_selling_items(10)
        
        if top_10:
            top_df = pd.DataFrame(top_10).T.reset_index()
            top_df.columns = ['Item', 'Quantity', 'Revenue']
            top_df['Revenue'] = top_df['Revenue'].apply(lambda x: f"Rs. {x:,.0f}")
            
            st.dataframe(top_df, use_container_width=True, hide_index=True)
        else:
            st.info("📭 No sales data available")
    
    st.divider()
    
    # Summary Stats
    st.markdown("### 📋 Summary Statistics")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Total Items",
            f"{inventory_summary['total_items']:,}",
            help="Total unique items in inventory"
        )
    
    with col2:
        st.metric(
            "Inventory Value",
            f"Rs. {inventory_summary['total_value']:,.0f}",
            help="Total cost of inventory"
        )
    
    with col3:
        st.metric(
            "Avg Stock Age",
            f"{inventory_summary['avg_age']:.0f} days",
            help="Average age of inventory items"
        )
    
    with col4:
        old_pct = (inventory_summary['old_stock_items'] / max(inventory_summary['total_items'], 1)) * 100
        st.metric(
            "Old Stock %",
            f"{old_pct:.1f}%",
            delta=f"{inventory_summary['old_stock_items']} items",
            delta_color="inverse",
            help="Percentage of stock older than 90 days"
        )

# Footer
st.divider()
st.markdown("""
<div style='text-align: center; color: #888; padding: 1rem;'>
    <strong>SME AI Business Assistant v3.0</strong><br>
    Powered by OpenAI GPT-4 • Voice + Text Support • Thread Management<br>
    Made with ❤️ for Pakistani Entrepreneurs
</div>
""", unsafe_allow_html=True)