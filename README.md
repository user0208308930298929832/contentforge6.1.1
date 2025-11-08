# ContentForge v6.1.1 Starter (stable)
- UI limpa (Apple-like), inputs com texto branco
- Geração de conteúdo inteligente (4 tipos) + ⭐ Nossa Recomendação
- Hashtag Genius (top 5)
- Calendário arrastável estável (streamlit-calendar) e detalhe num clique
- Créditos funcionais (data/credits.json)

## Run local
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py

## Secrets
OPENAI_API_KEY=...
OPENAI_MODEL=gpt-4o-mini
