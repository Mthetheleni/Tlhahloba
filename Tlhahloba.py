# Tlhahloba.py (refactored)
import streamlit as st
import pandas as pd
from collections import Counter
import chardet
import io
import traceback

# ---- Optional libraries ----
try:
    import nltk
    from nltk import FreqDist, ngrams, Text as NltkText
    from nltk.tokenize import RegexpTokenizer, sent_tokenize
    NLTK_AVAILABLE = True
except Exception as e:
    NLTK_AVAILABLE = False

try:
    from wordcloud import WordCloud
    import matplotlib.pyplot as plt
    WORDCLOUD_AVAILABLE = True
except Exception:
    WORDCLOUD_AVAILABLE = False

try:
    from keyness import log_likelihood
    KEYNESS_AVAILABLE = True
except Exception:
    KEYNESS_AVAILABLE = False

# ---- App configuration ----
st.set_page_config(page_title="🔬 Uhlelo Lokuhlaziya Imibhalo", layout="wide")

# If running in "bare mode" (python interpreter), warn user
def check_streamlit_context():
    # This helper tries to detect if app launched via 'streamlit run'
    try:
        from streamlit import runtime
        # If we can access runtime.scriptrunner, assume ok. Otherwise show info.
        # We won't raise — just display a helpful notice.
        return True
    except Exception:
        return False

if not check_streamlit_context():
    st.warning("⚠️ QAPHELA: Qalisa lolu hlelo nge: `streamlit run Tlhahloba.py`. "
               "Ukusebenzisa 'Run' ku-IDE nakho kungaveza izixwayiso (Session state may not work).")

# ---- Helpers ----
@st.cache_data
def ensure_punkt() -> bool:
    """Ensure punkt tokenizer exists; attempt to download if missing."""
    if not NLTK_AVAILABLE:
        return False
    try:
        nltk.data.find("tokenizers/punkt")
        return True
    except LookupError:
        try:
            nltk.download("punkt", quiet=True)
            nltk.data.find("tokenizers/punkt")
            return True
        except Exception:
            return False

@st.cache_data
def get_tokenizer():
    """Return a tokenizer object. Use nltk RegexpTokenizer when available, else a fallback."""
    if NLTK_AVAILABLE:
        try:
            return RegexpTokenizer(r"\w+")
        except Exception:
            pass
    # Fallback: very simple tokenizer
    class SimpleTokenizer:
        def tokenize(self, text):
            if not text:
                return []
            return [t for t in "".join(ch if ch.isalnum() else " " for ch in text).split() if t]
    return SimpleTokenizer()

def safe_decode(raw_bytes: bytes):
    """Detect encoding and decode bytes with fallback; returns (text, encoding_used)."""
    if raw_bytes is None:
        return "", "none"
    try:
        detected = chardet.detect(raw_bytes) or {}
        enc = detected.get("encoding") or "utf-8"
        try:
            text = raw_bytes.decode(enc)
            return text, enc
        except Exception:
            # fallback list
            for fallback in ("utf-8", "latin-1", "cp1252"):
                try:
                    text = raw_bytes.decode(fallback)
                    return text, fallback
                except Exception:
                    continue
            # Last resort: replace errors
            try:
                return raw_bytes.decode("utf-8", errors="replace"), "utf-8-replace"
            except Exception:
                return "", "unknown"
    except Exception:
        return "", "unknown"

@st.cache_data
def tokens_to_freq_df(tokens):
    """Return DataFrame with columns: Igama, Isibalo, Amaphesenti."""
    total = len(tokens) if tokens else 0
    if total == 0:
        return pd.DataFrame(columns=["Igama", "Isibalo", "Amaphesenti"])
    counter = Counter(tokens)
    rows = sorted(counter.items(), key=lambda x: x[1], reverse=True)
    df = pd.DataFrame(rows, columns=["Igama", "Isibalo"])
    df["Amaphesenti"] = (df["Isibalo"] / total * 100).round(2)
    return df

@st.cache_data
def tokens_to_ngram_df(tokens, n, top_n=50):
    """Return an n-gram DataFrame with columns [f"{n}-wonhlamvunye","Isibalo"]"""
    if not tokens or n <= 0:
        return pd.DataFrame(columns=[f"{n}-wonhlamvunye", "Isibalo"])
    if n == 1:
        counter = Counter(tokens)
        rows = sorted(counter.items(), key=lambda x: x[1], reverse=True)[:top_n]
        return pd.DataFrame(rows, columns=[f"{n}-wonhlamvunye", "Isibalo"])
    if len(tokens) < n:
        return pd.DataFrame(columns=[f"{n}-wonhlamvunye", "Isibalo"])
    grams = ngrams(tokens, n) if NLTK_AVAILABLE else (tuple(tokens[i:i+n]) for i in range(len(tokens)-n+1))
    joined = (" ".join(g) for g in grams)
    counter = Counter(joined)
    rows = sorted(counter.items(), key=lambda x: x[1], reverse=True)[:top_n]
    return pd.DataFrame(rows, columns=[f"{n}-wonhlamvunye", "Isibalo"])

@st.cache_data
def letter_freq_df(text):
    letters = [ch.lower() for ch in text if ch.isalpha()]
    total = len(letters)
    if total == 0:
        return pd.DataFrame(columns=["Uhlamvu", "Isibalo", "Amaphesenti"])
    counter = Counter(letters)
    rows = sorted(counter.items(), key=lambda x: x[1], reverse=True)
    df = pd.DataFrame([{"Uhlamvu": k.upper(), "Isibalo": v, "Amaphesenti": round(v/total*100, 2)} for k, v in rows])
    return df

def df_to_bytes_csv(df: pd.DataFrame) -> bytes:
    """Return CSV bytes (utf-8) for download; preserve custom extension in filename by caller."""
    buf = io.BytesIO()
    df.to_csv(buf, index=False, encoding="utf-8")
    buf.seek(0)
    return buf.read()

def fig_to_png_bytes(fig) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=300)
    buf.seek(0)
    return buf.read()

# ---- UI ----
st.title("🔬 Uhlelo Lokuhlaziya Imibhalo")
st.markdown("### Uhlelo LwesiZulu Lokuhlaziya Imibhalo")
st.markdown("---")

# Sidebar author
with st.sidebar:
    st.markdown("### 👥 Umlobi wohlelo")
    st.info(
        "**Lolu hlelo lusungulwe ngu:**\n\n"
        "🎓 **Mthuli Buthelezi**\n\n"
        "🎓 **Ubuchwepheshe boLuntu**\n\n"
        "**mthulibuthelezi08@gmail.com**"
    )

# Ensure punkt if nltk present
if NLTK_AVAILABLE:
    if not ensure_punkt():
        st.warning("⚠️ I-NLTK 'punkt' tokenizer ayitholakali futhi ayikwazanga ukulanda. Imisebenzi ethile ingase ingasebenzi.")

# Tokenizer (fallback safe)
tokenizer = get_tokenizer()

st.write("📂 Faka umbhalo (.txt) ukuze uwuhlaziye.")
uploaded_file = st.file_uploader("📁 Khetha umbhalo", type=["txt", "text"])

# Initialize session state elements
if "text" not in st.session_state:
    st.session_state.text = ""
if "tokens" not in st.session_state:
    st.session_state.tokens = []
if "filename" not in st.session_state:
    st.session_state.filename = "ungachazi"

if uploaded_file:
    st.success(f"✅ Ifayela elifakiwe: {uploaded_file.name}")
    try:
        raw = uploaded_file.read()
        text, used_enc = safe_decode(raw)
        if text == "":
            st.error("❌ Ifayela alinakho okuqukethwe noma alifundeki ngemuva kokuzama izindlela zokudayela.")
        else:
            st.session_state.text = text
            st.session_state.filename = uploaded_file.name
            # Tokenize — keep lowercase for consistent counts
            try:
                token_list = tokenizer.tokenize(text)
                token_list = [t.lower() for t in token_list]  # normalise
            except Exception:
                # fallback naive tokenization
                token_list = [t for t in "".join(ch if ch.isalnum() else " " for ch in text).split() if t]
            st.session_state.tokens = token_list

            # Show basic file stats
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("📝 Ukuxilonga (encoding)", used_enc)
            with col2:
                st.metric("📊 Isibalo samagama", f"{len(token_list):,}")
            with col3:
                st.metric("📄 Isibalo sezinhlamvu", f"{len(text):,}")

    except Exception as e:
        st.error("❌ Iphutha ngesikhathi sokufunda ifayela.")
        st.exception(e)

# If no file, prompt
if not uploaded_file:
    st.info("Loba ifayela ukuze uqalise ukuhlaziya. Qalisa nge: `streamlit run Tlhahloba.py` uma ubona izexwayiso.")
    st.stop()

# Build analysis options preserving custom preference for extension labels (Option B)
analysis_options = [
    "📊 Uhlumagama",
    "🔍 Imvumelwanomagama",
    "🔗 Onhlamvunye",
    "📈 Isibalo samagama",
    "🔤 Isibalo sezinhlamvu zamagama",
]
if KEYNESS_AVAILABLE:
    analysis_options.insert(2, "🎯 Ubungqikithimagama")
if WORDCLOUD_AVAILABLE:
    analysis_options.append("☁️ Amafumagama")

analysis_type = st.selectbox("🔬 Khetha uhlobo lokuhlaziya:", analysis_options)

tokens = st.session_state.tokens
text = st.session_state.text

st.markdown("---")

# ----- Analysis: Uhlumagama -----
if analysis_type == "📊 Uhlumagama":
    st.header("📊 Ukuhlaziya uhlumagama")
    try:
        with st.spinner("🔄 Ukukhiqiza isibalo sohlumagama..."):
            freq_df = tokens_to_freq_df(tokens)
        if freq_df.empty:
            st.warning("⚠️ Akekho amagama atholakele.")
        else:
            # Slider bounds
            max_rows = max(1, len(freq_df))
            slider_max = max(50, min(500, max_rows))
            top_n = st.slider("Veza amagama asetshenziswe kakhulu", 5, slider_max, min(50, max_rows))
            min_freq = st.slider("Isibalo esiphansi (>=1)", 1, max(1, int(freq_df["Isibalo"].max())), 1)

            filtered = freq_df[freq_df["Isibalo"] >= min_freq].head(top_n)
            st.dataframe(filtered, use_container_width=True)

            # Download — keep custom .i-csv and custom MIME label
            csv_bytes = df_to_bytes_csv(filtered)
            st.download_button(
                "📥 Guqula kube yisigudlo esiyi-CSV",
                csv_bytes,
                file_name=f"igama_isibalo_salo_{st.session_state.filename}.i-csv",
                mime="Uhlumagama olusesigudlweni esiyi-csv"
            )
    except Exception as e:
        st.error("❌ Ukwenza uhlumagama kwehlulekile.")
        st.text(traceback.format_exc())

# ----- Analysis: Imvumelwanomagama (Concordance) -----
elif analysis_type == "🔍 Imvumelwanomagama":
    st.header("🔍 Ukuhlaziya imvumelwanomagama")
    try:
        search_word = st.text_input("🔎 Loba igama (Loba igama okuzoxilongwa imvumelwano yalo):", placeholder="Loba igama...").strip().lower()
        if search_word:
            with st.spinner(f"🔄 Ukukhangela igama '{search_word}'..."):
                concordance_list = []
                if NLTK_AVAILABLE:
                    try:
                        nltk_text_obj = NltkText(tokens)
                        concordance_list = nltk_text_obj.concordance_list(search_word)
                    except Exception:
                        concordance_list = []
                # fallback naive search
                if not concordance_list:
                    for i, tok in enumerate(tokens):
                        if tok == search_word:
                            start = max(0, i - 7)
                            end = min(len(tokens), i + 7)
                            line = " ".join(tokens[start:end])
                            concordance_list.append(type("C", (), {"line": line}))
                if concordance_list:
                    st.success(f"✅ Kutholakale {len(concordance_list)} kokusetshenziswa kwegama elithi '{search_word}'")
                    rows = [{"Umugqa #": i + 1, "Indawo": c.line} for i, c in enumerate(concordance_list)]
                    concord_df = pd.DataFrame(rows)
                    st.dataframe(concord_df, use_container_width=True)
                    st.download_button(
                        "📥 Londoloza Imvumelwanomagama",
                        df_to_bytes_csv(concord_df),
                        file_name=f"Imvumelwanomagama_{search_word}_{st.session_state.filename}.i-csv",
                        mime="Imvumelwanomagama esesigudlweni esiyi-csv"
                    )
                else:
                    st.warning(f"⚠️ Ayikho imvumelwanomagama etholakalile yegama elithi: '{search_word}'")
        else:
            st.info("Loba igama ukuze uqale ukuhlaziya imvumelwano yalo.")
    except Exception as e:
        st.error("❌ Ukuqoqa imvumelwanomagama kwehlulekile.")
        st.text(traceback.format_exc())

# ----- Analysis: Ubungqikithimagama (Keyness) -----
elif analysis_type == "🎯 Ubungqikithimagama" and KEYNESS_AVAILABLE:
    st.header("🎯 Ukuhlaziya ubungqikithimagama")
    st.info("📋 Faka umbhalo ocutshungulwayo ukuze uqhathaniswe nalowo oyisendlalelo.")
    try:
        reference_file = st.file_uploader("📁 Khetha umbhalo oyisendlalelo", type=["txt"], key="ref")
        if reference_file:
            raw_ref = reference_file.read()
            ref_text, ref_enc = safe_decode(raw_ref)
            if not ref_text:
                st.error("❌ Umbhalo oyisendlalelo awufundeki.")
            else:
                with st.spinner("🔄 Ukukhiqiza ubungqikithimagama..."):
                    # prepare sentence-token lists
                    try:
                        ref_sents = [get_tokenizer().tokenize(s) for s in sent_tokenize(ref_text)] if NLTK_AVAILABLE else [get_tokenizer().tokenize(ref_text)]
                        corpus_sents = [get_tokenizer().tokenize(s) for s in sent_tokenize(text)] if NLTK_AVAILABLE else [get_tokenizer().tokenize(text)]
                        keyness_results = log_likelihood(corpus_sents, ref_sents)
                        key_df = pd.DataFrame(keyness_results, columns=["Igama", "i-Log Likelihood"])
                        key_df["Ubumqoka"] = key_df["i-Log Likelihood"].apply(
                            lambda x: "Okuphezulu kakhulu" if x > 15.13 else
                                      "Okuphezulu" if x > 10.83 else
                                      "Okuphakathi" if x > 6.63 else "Low"
                        )
                        st.dataframe(key_df.head(100), use_container_width=True)
                        st.download_button(
                            "📥 Londoloza isibalo semiphumela yobungqikithimagama",
                            df_to_bytes_csv(key_df),
                            file_name=f"Ubungqikithimagama_{st.session_state.filename}.i-csv",
                            mime="Ubungqikithimagama obusesigudlweni esiyi-csv"
                        )
                    except Exception:
                        st.error("❌ Ukuhlaziya ubungqikithimagama kwehlulekile.")
                        st.text(traceback.format_exc())
    except Exception:
        st.error("❌ Ukuqaliswa kwe-Ubungqikithimagama kwehlulekile.")
        st.text(traceback.format_exc())

# ----- Analysis: Onhlamvunye (n-grams) -----
elif analysis_type == "🔗 Onhlamvunye":
    st.header("🔗 Ukuhlaziya onhlamvunye")
    try:
        col1, col2 = st.columns(2)
        with col1:
            n = st.slider("📏 Khetha inani lonhlamvunye (n)", 1, 5, 2)
        with col2:
            top_n = st.slider("📊 Khetha ukuba ufuna ukuveza onhlamvunye abangakanani", 5, 500, 50)
        with st.spinner("🔄 Ukukhiqiza onhlamvunye..."):
            ngram_df = tokens_to_ngram_df(tokens, n, top_n)
        if ngram_df.empty:
            st.warning("⚠️ Azikho iziphumo ezanele zokukhiqiza onhlamvunye.")
        else:
            st.dataframe(ngram_df, use_container_width=True)
            st.download_button(
                "📥 Londoloza onhlamvunye",
                df_to_bytes_csv(ngram_df),
                file_name=f"{n}grams_{st.session_state.filename}.i-csv",
                mime="Onhlamvunye abasesigudlweni esiyi-csv"
            )
    except Exception:
        st.error("❌ Ukuhlaziywa konhlamvunye kwehlulekile.")
        st.text(traceback.format_exc())

# ----- Analysis: Amafumagama (WordCloud) -----
elif analysis_type == "☁️ Amafumagama":
    st.header("☁️ Ukukhiqiza isithombe samafumagama")
    if not WORDCLOUD_AVAILABLE:
        st.info("Ukukhiqizwa kwamafumagama akwazeki ngoba i-'wordcloud' noma 'matplotlib' ayitholakali kule nhlangano.")
    else:
        try:
            col1, col2 = st.columns(2)
            with col1:
                max_words = st.slider("Isibalo samagama avele esithombeni", 20, 500, 100)
            with col2:
                min_freq = st.slider("Ubungako bamagama okufanele babe nakho ukuze avele", 1, 10, 2)
            with st.spinner("🎨 Ukukhiqizwa kwamafumagama..."):
                counter = Counter(tokens)
                filtered = {w: c for w, c in counter.items() if c >= min_freq}
                if not filtered:
                    st.warning("⚠️ Azikho amagama anesibalo esanele sokubonisa.")
                else:
                    wc = WordCloud(width=800, height=400, background_color="white", max_words=max_words)
                    wc.generate_from_frequencies(filtered)
                    fig, ax = plt.subplots(figsize=(10, 5))
                    ax.imshow(wc, interpolation="bilinear")
                    ax.axis("off")
                    st.pyplot(fig)
                    # prepare PNG bytes
                    png_bytes = fig_to_png_bytes(fig)
                    st.download_button(
                        "📥 Londoloza amafumagama",
                        png_bytes,
                        file_name=f"amafumagama_{st.session_state.filename}.png",
                        mime="isithombe/png"
                    )
                    plt.close(fig)
        except Exception:
            st.error("❌ Ukukhiqiza amafumagama kwehlulekile.")
            st.text(traceback.format_exc())

# ----- Analysis: Isibalo sezinhlamvu -----
elif analysis_type == "🔤 Isibalo sezinhlamvu zamagama":
    st.header("🔤 Ukuhlaziya isibalo sezinhlamvu zamagama")
    try:
        with st.spinner("🔄 Ukuhlaziya izinhlamvu..."):
            ldf = letter_freq_df(text)
        if ldf.empty:
            st.warning("⚠️ Akukho izinhlamvu ezitholakale.")
        else:
            st.dataframe(ldf, use_container_width=True)
            total_letters = int(ldf["Isibalo"].sum())
            unique_letters = len(ldf)
            most_common = ldf.iloc[0] if not ldf.empty else {"Uhlamvu": "N/A", "Isibalo": 0, "Amaphesenti": 0}
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("🔤 Isibalo sezinhlamvu zonke", f"{total_letters:,}")
            with col2:
                st.metric("🎯 Izinhlamvu ezingajwayelekile", f"{unique_letters:,}")
            with col3:
                st.metric("📊 Uhlamvu olusetshenziswe kakhulu", f"{most_common['Uhlamvu']} ({most_common['Amaphesenti']}%)")
            st.download_button(
                "📥 Londoloza isibalo sokusetshenziswa kwezinhlamvu",
                df_to_bytes_csv(ldf),
                file_name=f"uhlamvu_ukusabalala_kwalo_{st.session_state.filename}.i-csv",
                mime="isibalo sezinhlamvu zamagama esesesigudlweni esiyi-csv"
            )
    except Exception:
        st.error("❌ Ukuhlaziywa kwezinhlamvu kwehlulekile.")
        st.text(traceback.format_exc())

# ----- Isibalo samagama summary -----
elif analysis_type == "📈 Isibalo samagama":
    st.header("📈 Ukukhiqiza isibalo samagama")
    try:
        total_words = len(tokens)
        unique_words = len(set(tokens))
        total_chars = len(text)
        try:
            sentences = sent_tokenize(text) if NLTK_AVAILABLE else [s for s in text.split(".") if s.strip()]
        except Exception:
            sentences = [s for s in text.split(".") if s.strip()]
        total_sentences = len(sentences)

        col1, col2 = st.columns(2)
        with col1:
            st.metric("📝 Isibalo esiphelele samagama onke", f"{total_words:,}")
            st.metric("🔤 Isibalo esiphelele sezinhlamvu zamagama", f"{total_chars:,}")
            st.metric("📄 Isibalo esiphelele semisho yonke", f"{total_sentences:,}")
        with col2:
            st.metric("🎯 Amagama angajwayelekile", f"{unique_words:,}")
            diversity = (unique_words / total_words) if total_words else 0
            st.metric("📊 Ukwehlukahlukana kwamagama", f"{diversity:.3f}")
            if total_sentences:
                st.metric("📏 Isilinganiso samagama/Isilinganiso semisho", f"{(total_words / total_sentences):.1f}")

        # Additional summary table
        word_lengths = [len(w) for w in tokens] if tokens else []
        avg_word_len = (sum(word_lengths) / len(word_lengths)) if word_lengths else 0
        stats = {
            "Izincukathamanani": [
                "Isilinganiso sobude begama ngalinye",
                "Ubude begama obufishane kakhulu",
                "Ubude begama obubude kakhulu",
                "Izinhlamvu zamagama",
                "Ukunotha kolimi (%)"
            ],
            "Value": [
                f"{avg_word_len:.2f} characters",
                f"{min(word_lengths)} characters" if word_lengths else "N/A",
                f"{max(word_lengths)} characters" if word_lengths else "N/A",
                f"{len([c for c in text if not c.isspace()]):,}",
                f"{(unique_words/total_words)*100:.2f}%" if total_words else "0.00%"
            ]
        }
        stats_df = pd.DataFrame(stats)
        st.subheader("📋 Izincukatha ezipheleleyo")
        st.dataframe(stats_df, use_container_width=True)
    except Exception:
        st.error("❌ Ukukhiqizwa kwezibalo samagama kwehlulekile.")
        st.text(traceback.format_exc())

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666;'>
    <p><strong>🔬 Uhlelo LwesiZulu Lokuhlaziya Imibhalo</strong></p>
    <p><em>Uhlelo Lwesizindalwazi Lokucwaninga kanye Nokufunda Ulimi LwesiZulu</em></p>
</div>
""", unsafe_allow_html=True)
