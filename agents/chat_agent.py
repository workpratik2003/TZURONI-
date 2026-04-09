import os
import sys

# Ensure Hermes agent is in path
hermes_path = os.path.join(os.path.dirname(__file__), "..", "hermes-agent-code", "hermes-agent-main")
if hermes_path not in sys.path:
    sys.path.append(hermes_path)

try:
    from run_agent import AIAgent
except ImportError:
    AIAgent = None

from agents.data_agent import DataAgent
from agents.sentiment_agent import SentimentAgent

class ChatbotAgent:
    def __init__(self, model="openrouter/google/gemma-7b-it:free"):
        self.data_agent = DataAgent()
        self.sentiment_agent = SentimentAgent()
        
        # Hermes handles memory natively if we pass history back
        self.agent = AIAgent(
            model=model,
            quiet_mode=True,
            ephemeral_system_prompt=(
                "You are an NSE/BSE Trading Assistant Bot analyzing stock trends. "
                "Base your trading recommendations STRICTLY on the provided context (deals and transcripts). "
                "Cite your sources using [Channel @ Timestamp]. Do not hallucinate. Provide clear recommendations based on sentiment."
            )
        ) if AIAgent else None
        
    def populate_index(self, max_videos=5):
        try:
            self.sentiment_agent.process_and_index_videos(max_videos)
        except ValueError as e:
            print(f"Index population skipped: {e}")

    def chat_loop(self):
        print("====== CrowdWisdomTrading AI Chat Bot ======")
        if not self.agent:
            print("ERROR: Hermes AIAgent failed to import. Check installation.")
            return

        print("(Type 'exit' to quit)\n")
        
        history = []
        while True:
            try:
                user_input = input("User: ")
            except EOFError:
                break
                
            if user_input.lower() in ['exit', 'quit']:
                break
                
            # Context Retrieval (RAG & Live Data)
            context_pieces = []
            
            # 1. Deals data (if mentioned)
            if "deal" in user_input.lower() or "bulk" in user_input.lower() or "block" in user_input.lower():
                deals_summary = self.data_agent.get_summary()
                context_pieces.append(f"NSE Deals Data:\n{deals_summary}")
                
            # 2. Sentiment Data
            sentiment_context = self.sentiment_agent.query_sentiment(user_input)
            context_pieces.append(f"YouTube Creator Transcripts Sentiment Context:\n{sentiment_context}")
            
            injected_context = "\n\n".join(context_pieces)
            augmented_prompt = f"Context Information:\n{injected_context}\n\nUser Question: {user_input}"
            
            # Execute Agent Conversation
            result = self.agent.run_conversation(augmented_prompt, conversation_history=history)
            history = result["messages"]
            print(f"\nBot: {result['final_response']}\n")
            
            # Hermes Built-in Closed Learning Loop
            # The agent persists knowledge organically, but we explicitly feed chat feedback.
            feedback = input("[Closed Learning Loop] Rate this response good/bad/skip: ")
            if feedback.lower() in ["good", "bad"]:
                feedback_prompt = f"[SYSTEM FEEDBACK] The user rated your last response as '{feedback.upper()}'. Validate your extraction rules and presentation format."
                res2 = self.agent.run_conversation(feedback_prompt, conversation_history=history)
                history = res2["messages"]
                print("Bot: Registered feedback and updated internal state.")
