

from google import genai

client = genai.Client(api_key="AIzaSyDlh-LNEE8_QbxB6ONr3D5C6y28V2fTTls")

response = client.models.generate_content(
    model="gemini-2.0-flash",
    contents=["How does AI work?"]
)
print(response.text)