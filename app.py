
import os, io, json, base64, random
from datetime import date, datetime
import pandas as pd
import streamlit as st

try:
    from openai import OpenAI
except Exception:
    OpenAI = None

USE_CAL = True
try:
    from streamlit_calendar import calendar
except Exception:
    USE_CAL = False

st.set_page_config(page_title="ContentForge v6.1.1 Starter", page_icon="🍏", layout="wide")
st.markdown(open("assets/apple.css").read(), unsafe_allow_html=True)

def init_state():
    if "posts" not in st.session_state: st.session_state["posts"] = []
    if "schedule" not in st.session_state: st.session_state["schedule"] = []
    if "brand" not in st.session_state:
        st.session_state["brand"] = {"name":"Print Nest","niche":"moda sustentável","tone":"profissional"}
    if "credits" not in st.session_state:
        try:
            st.session_state["credits"] = json.load(open("data/credits.json"))
        except Exception:
            st.session_state["credits"] = {"plan":"Starter","credits":50,"used":0,"images_today":0,"date":str(date.today())}
init_state()

def save_credits():
    try: json.dump(st.session_state["credits"], open("data/credits.json","w"))
    except Exception: pass

if st.session_state["credits"]["date"] != str(date.today()):
    st.session_state["credits"]["images_today"] = 0
    st.session_state["credits"]["date"] = str(date.today()); save_credits()

def consume_credits(n:int)->bool:
    c = st.session_state["credits"]
    if c["used"] + n > c["credits"]:
        st.warning("Créditos insuficientes. Compra mais créditos ou faz upgrade de plano.")
        return False
    c["used"] += n; save_credits(); return True

def credits_left()->int:
    c = st.session_state["credits"]; return max(0, c["credits"] - c["used"])

def get_openai():
    if OpenAI and os.getenv("OPENAI_API_KEY"): return OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    return None

POST_TYPES = [
    ("Educacional","📘"),
    ("Emocional","💬"),
    ("Promocional","💸"),
    ("Inspiracional","⚡"),
]

def gen_hashtags(niche:str)->list:
    cli = get_openai()
    if not cli:
        base = ["viral","foryou","dicas","pt","loja","moda","estilo","tendencia","sustentavel","look"]
        niche_tag = niche.replace(" ","").lower()[:16]
        return [niche_tag] + base[:9]
    prompt = f"Gera 10 hashtags em pt-PT (sem #) para '{niche}'. Responde só com lista separada por vírgulas."
    try:
        res = cli.responses.create(model=os.getenv("OPENAI_MODEL","gpt-4o-mini"), input=prompt, temperature=0.2)
        txt = res.output_text
        tags = [t.strip().strip('#') for t in txt.replace('\\n',' ').split(',') if t.strip()]
        return tags[:10]
    except Exception:
        return ["conteudo","marketing","foryou","pt","negocio","viral","instagram","tiktok","dicas","trends"]

def craft_caption(niche:str, tone:str, ptype:str)->str:
    if ptype=="Educacional":
        hook = f"Ninguém te diz isto sobre {niche}: 3 passos simples que mudam tudo."
        body = "1) Tema por dia • 2) Escreve primeiro o gancho • 3) Mantém CTA única. Consistência > perfeição."
        cta = "Se queres a checklist, comenta 'quero' e eu envio."
    elif ptype=="Emocional":
        hook = f"Há 1 ano quase desisti de {niche}."
        body = "O truque foi simplificar: 1 post/dia. Hoje recebo mensagens a dizer 'finalmente percebi'. Continua."
        cta = "Partilha com alguém que precisa disto."
    elif ptype=="Promocional":
        hook = f"Se queres resultados reais em {niche}, pára de improvisar."
        body = "Criei um calendário simples: ideias diárias, copy pronta e hashtags otimizadas. Menos stress, mais alcance."
        cta = "Escreve 'calendário' para receber o modelo."
    else: # Inspiracional
        hook = f"O teu conteúdo de {niche} não precisa de ser perfeito — precisa de existir."
        body = "1 vídeo imperfeito por dia > 1 perfeito por mês. A consistência é a tua vantagem injusta."
        cta = "Guarda isto para lembrar quando faltar motivação."
    return f"{hook}\n\n{body}\n\n{cta}\n\n#ContentForge"

def score_post(caption:str, hashtags:str)->tuple[int,float,float]:
    v = 60 + ("?" in caption)*6 + any(w in caption.lower() for w in ["guarda","comenta","partilha","escreve"])*8
    v += (len(hashtags.split("#"))>=5)*6
    v = max(55, min(97, v + random.randint(-5,8)))
    fit = 60 + any(w in caption.lower() for w in ["consist", "guia", "checklist", "calend"])*10
    fit = max(55, min(95, fit + random.randint(-4,6)))
    total = round((0.6*v + 0.4*fit), 2)
    return v, fit, total

def generate_posts(niche:str, tone:str, platforms:list, total:int):
    # gera 4 tipos e escolhe os melhores até total
    tags = gen_hashtags(niche)
    tag_str = " ".join(f"#{t}" for t in tags[:5])
    out = []
    for plat in platforms:
        for (ptype, icon) in POST_TYPES:
            caption = craft_caption(niche, tone, ptype)
            v, fit, tot = score_post(caption, tag_str)
            out.append({
                "id": f"post_{len(out)+1}",
                "platform": plat,
                "title": f"{icon} {plat.title()} — {ptype}",
                "ptype": ptype,
                "caption": caption,
                "hashtags": tag_str,
                "virality": int(v),
                "fit": round(fit,2),
                "total": tot,
                "image_b64": None
            })
    out.sort(key=lambda x: x["total"], reverse=True)
    out = out[:max(1,total)]
    if out:
        out[0]["recommended"] = True
    return out

def get_image_b64(prompt:str, size="512x512"):
    cli = get_openai()
    if not cli: return None
    try:
        r = cli.images.generate(model="gpt-image-1", prompt=prompt, size=size, n=1)
        return r.data[0].b64_json
    except Exception:
        return None

# Sidebar
with st.sidebar:
    st.header("🪪 Marca")
    b = st.session_state["brand"]
    b["name"] = st.text_input("Nome", value=b["name"])
    b["niche"] = st.text_input("Nicho/Tema", value=b["niche"])
    b["tone"] = st.selectbox("Tom", ["profissional","casual","emocional","premium"], index=0)
    st.session_state["brand"] = b
    st.markdown("---")
    colc1, colc2 = st.columns(2)
    with colc1: st.metric("🔋 Créditos", credits_left())
    with colc2: st.caption(f"Plano: {st.session_state['credits']['plan']}")
    if st.button("↺ Reset demo"): st.session_state["posts"]=[]; st.session_state["schedule"]=[]; st.toast("Sessão limpa.")

st.title("ContentForge v6.1.1 Starter 🍏")
st.caption("Geração inteligente com ⭐ Nossa Recomendação + Calendário arrastável.")

tabs = st.tabs(["🧠 Gerar Conteúdo", "📅 Calendário", "📊 Performance"])

with tabs[0]:
    st.subheader("Geração inteligente (misto TikTok/Instagram)")
    col1,col2,col3 = st.columns([2,1,1])
    platforms = col1.multiselect("Plataformas", ["instagram","tiktok"], default=["instagram","tiktok"])
    qty = col2.slider("Qtde total", 2, 10, 4)
    include_img = col3.checkbox("Imagem IA 512px", value=True)

    if st.button("⚡ Gerar agora"):
        if consume_credits(max(1, qty)):
            posts = generate_posts(st.session_state["brand"]["niche"], st.session_state["brand"]["tone"], platforms or ["instagram"], qty)
            if include_img:
                for p in posts:
                    if st.session_state["credits"]["images_today"] < 3:
                        b64 = get_image_b64(f"{st.session_state['brand']['niche']} em fundo branco, clean, estética Apple, sem texto.")
                        if b64:
                            p["image_b64"] = b64
                            st.session_state["credits"]["images_today"] += 1; save_credits()
            st.session_state["posts"].extend(posts)
            st.success("Ideias geradas. Revê abaixo e adiciona ao calendário.")

    for p in st.session_state["posts"][:min(20, len(st.session_state['posts']))]:
        st.markdown('<div class="cf-card">', unsafe_allow_html=True)
        title = p["title"]
        if p.get("recommended"): title = f"{title}  <span class='cf-badge'>⭐ Nossa recomendação</span>"
        st.markdown(f"<div class='cf-title'>{title} <span class='cf-chip'>{p['platform']}</span></div>", unsafe_allow_html=True)
        st.write(p["caption"]); st.caption("Hashtags: " + p["hashtags"])
        c1,c2,c3 = st.columns(3)
        c1.metric("Virality", f"{p['virality']}/100")
        c2.metric("Brand Fit", f"{p['fit']}")
        c3.metric("Score total", f"{p['total']}")
        if p.get("image_b64"):
            st.image(io.BytesIO(base64.b64decode(p["image_b64"])), caption="Thumbnail IA (512px)", use_column_width=False)
        day = st.date_input("Dia", value=date.today(), key=f"d_{p['id']}")
        time = st.time_input("Hora", key=f"t_{p['id']}")
        if st.button("📅 Adicionar ao calendário", key=f"add_{p['id']}"):
            event = {
                "title": p["title"],
                "start": datetime.combine(day, time).isoformat(),
                "extendedProps": {
                    "platform": p["platform"], "caption": p["caption"], "hashtags": p["hashtags"],
                    "virality": p["virality"], "fit": p["fit"], "total": p["total"]
                }
            }
            sched = list(st.session_state.get("schedule", []))
            sched.append(event)
            st.session_state["schedule"] = sched
            st.toast("Adicionado ao calendário.")
        st.markdown('</div>', unsafe_allow_html=True)

with tabs[1]:
    st.subheader("Calendário")
    events = st.session_state.get("schedule", [])
    if USE_CAL:
        options = {"initialView":"timeGridWeek","slotMinTime":"08:00:00","slotMaxTime":"22:00:00"}
        cal = calendar(events=events, options=options, key="cal")
        if isinstance(cal, dict) and cal.get("eventsSet"):
            st.session_state["schedule"] = cal["eventsSet"]
        st.caption("<span class='cf-hint'>Arrasta para outro horário/dia. Clica para ver resumo.</span>", unsafe_allow_html=True)
    else:
        st.info("Componente de calendário não disponível. Lista como fallback:")
        if events: st.dataframe(pd.DataFrame(events), use_container_width=True, hide_index=True)
        else: st.caption("Sem eventos. Adiciona a partir de 'Gerar Conteúdo'.")

    st.markdown("---")
    st.markdown("### Detalhes do post")
    if events:
        titles = [e["title"] for e in events]
        sel = st.selectbox("Escolhe um evento", options=["—"]+titles)
        if sel != "—":
            e = next(x for x in events if x["title"]==sel)
            ep = e.get("extendedProps", {})
            st.markdown('<div class="cf-card">', unsafe_allow_html=True)
            st.write(f"**Plataforma:** {ep.get('platform','-')}  |  **Quando:** {e.get('start','-')}")
            st.write("**Legenda**"); st.write(ep.get("caption",""))
            st.caption("Hashtags: " + ep.get("hashtags",""))
            c1,c2,c3 = st.columns(3)
            c1.metric("Virality", f"{ep.get('virality',0)}/100")
            c2.metric("Brand Fit", f"{ep.get('fit',0)}")
            c3.metric("Score total", f"{ep.get('total',0)}")
            if st.button("Remover do calendário"):
                st.session_state["schedule"] = [x for x in events if x["title"]!=sel]
                st.toast("Removido.")
            st.markdown('</div>', unsafe_allow_html=True)

with tabs[2]:
    st.subheader("Performance (simulada)")
    posts = st.session_state["posts"]
    if posts:
        avg_v = int(sum(p["virality"] for p in posts)/len(posts))
        avg_fit = round(sum(p["fit"] for p in posts)/len(posts),2)
        best = max(posts, key=lambda x: x["total"])
        c1,c2,c3 = st.columns(3)
        c1.metric("Virality médio", f"{avg_v}/100")
        c2.metric("Brand Fit médio", f"{avg_fit}")
        c3.metric("Melhor post", best["title"])
        st.caption("🔎 Métricas simuladas para demo do Starter. Métricas reais no plano Pro.")
    else:
        st.info("Gera alguns conteúdos para ver os indicadores.")
