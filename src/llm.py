"""Gemini API ile konuşan tek katman. Tüm model çağrıları buradan geçer."""
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv()

# Prompt gelişimini net görmek için bilerek küçük model. Deneyler boyunca sabit.
MODEL = "gemini-3.1-flash-lite"

_client = None


def get_client():
    global _client
    if _client is None:
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError(".env dosyasında GEMINI_API_KEY bulunamadı.")
        _client = genai.Client(api_key=key)
    return _client


def generate(prompt, system=None, schema=None, temperature=0, tools=None):
    """schema verilirse Pydantic nesnesi, verilmezse düz metin döndürür."""
    config = types.GenerateContentConfig(
        system_instruction=system,
        temperature=temperature,
        tools=tools,   # Tool Calling: Python fonksiyonlarını SDK otomatik çalıştırır
        response_mime_type="application/json" if schema else None,
        response_schema=schema,
    )
    for deneme in range(4):
        try:
            response = get_client().models.generate_content(
                model=MODEL, contents=prompt, config=config
            )
            return response.parsed if schema else response.text
        except errors.APIError as hata:
            # Limit veya yoğunluk hatasında bekleyip tekrar dene, diğerlerinde dur.
            if hata.code not in (429, 500, 503) or deneme == 3:
                raise
            time.sleep(10 * (deneme + 1))