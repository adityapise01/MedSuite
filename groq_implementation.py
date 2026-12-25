import os
from groq import Groq
from llm_interface import LLMInterface

class GroqImplementation(LLMInterface):
    def __init__(self, api_key=None):
        self.api_key = api_key or os.environ.get("GROQ_API_KEY")
        if not self.api_key:
            print("Warning: No GROQ_API_KEY provided. Please set the GROQ_API_KEY environment variable.")
        self.client = Groq(api_key=self.api_key)

    def generate_response(self, conversation_history, specific_prompt=None):
        messages = []
        if specific_prompt:
            messages.append({"role": "system", "content": specific_prompt})
            
        messages.extend(conversation_history)
        
        try:
            response = self.client.chat.completions.create(
                model="llama3-8b-8192",  # You can change this to "llama3-70b-8192" or "mixtral-8x7b-32768"
                messages=messages,
                max_tokens=1000,
                temperature=0.7
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            return f"Error: {str(e)}"
