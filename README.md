# PEO Quote Analyzer

AI-powered PEO quote extraction and comparison tool using Claude API.

## Features
- **PDF Quote Extraction**: Upload any PEO quote PDF and Claude extracts every cost category
- **Structured Data**: Medical plan tiers, dental/vision, admin fees, workers comp rates, SUTA/FUTA
- **Side-by-Side Comparison**: Compare multiple PEO providers with color-coded savings/increases
- **Cost Projections**: Annual cost calculations with per-employee breakdowns
- **Email Parser**: Monitor inbox for incoming quote emails and trigger extraction automatically
- **Export**: Comparison reports for client presentations

## Architecture
```
Email/Upload --> Claude API --> Structured JSON --> Comparison Engine
                   |                                      |
              PDF Parsing                     +-----------+-----------+
              (medical plans,                 |           |           |
               admin fees,              Side-by-Side   Cost       Report
               workers comp,            Comparison    Analysis   Generator
               taxes, etc.)
```

## Run Locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Tech Stack
- **AI**: Claude API (Anthropic) for document extraction
- **UI**: Streamlit
- **Data Processing**: pandas, openpyxl
- **Visualization**: Plotly
