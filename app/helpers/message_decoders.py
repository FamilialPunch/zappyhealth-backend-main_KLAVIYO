import whisper
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
image_model = ChatOpenAI(model="gpt-4o")
audio_model = whisper.load_model("base")

def audio_message_decoder(url):
    transcription = audio_model.transcribe(url)
    query = transcription["text"]
    print(f"Voice message --> {query}")
    print(f"Voice message --> {query}")
    print(f"Voice message --> {query}")
    return query

def image_message_decoder(image_url):
    message = HumanMessage(
        content=[
            {"type": "text", "text": "You need to extract text from the image."},
            {"type": "image_url", "image_url": {"url": image_url}},
        ],
    )
    response = image_model.invoke([message])
    print(f"Image message --> {response.content}")
    print(f"Image message --> {response.content}")
    print(f"Image message --> {response.content}")
    return f"User has sent image with this text --> {response.content}"