from agents.cnc_agent import cnc_generate_answer
import google.generativeai as genai

# Configure API key (hardcoded for now)
genai.configure(api_key="AIzaSyBXONd2P56mIw8eRhhv-07YMKFIK7BASZA")

query = "Explain CNC spindle speed in simple terms."

result = cnc_generate_answer(query)
print("Answer:\n", result["answer"])
print("Sources:\n", result["sources"])
