import streamlit as st

from src.llm import MODEL, generate

st.set_page_config(page_title="KiraKalkan", page_icon="🛡️", layout="wide")
st.title("🛡️ KiraKalkan")
st.caption(f"Yapay zeka destekli kira sözleşmesi analiz asistanı · {MODEL}")

if st.button("Model bağlantısını test et"):
    try:
        st.success(generate("Kendini tek cümleyle Türkçe tanıt."))
    except Exception as hata:
        st.error(str(hata))