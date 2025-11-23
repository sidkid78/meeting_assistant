from google import genai

# Ensure the client is initialized from the setup step
client = genai.Client()

def run_theme_assistant():
    """Simulates a conversational brainstorming session for baby shower themes."""
    print("🤖 Theme Assistant: Hello! What are some of your interests or ideas for the baby shower? (type 'quit' to exit)")

    # Create a new chat session
    chat = client.chats.create(model="gemini-2.5-flash")

    while True:
        user_input = input("You: ")
        if user_input.lower() == 'quit':
            print("\n🤖 Assistant: It was great brainstorming with you! Goodbye!")
            break

        print("🤖 Assistant: ", end="", flush=True)
        # Send the message and stream the response
        response_stream = chat.send_message_stream(user_input)
        for chunk in response_stream:
            print(chunk.text, end="", flush=True)
        print("\n")

# Example usage
run_theme_assistant()