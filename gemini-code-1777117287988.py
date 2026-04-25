import streamlit as st
import requests
import pandas as pd

# CONFIGURATIE (Haalt nu de key veilig uit de Secrets)
API_KEY = st.secrets["api_key"] 
HEADERS = {
    "x-rapidapi-key": API_KEY,
    "x-rapidapi-host": "v3.football.api-sports.io"
}

# Competitie ID's
LEAGUES = {
    "Eredivisie (NL)": 88,
    "Jupiler Pro League (BE)": 144,
    "Keuken Kampioen Divisie (NL)": 89,
    "Bundesliga (DE)": 78
}

def get_stats(team_id):
    """Haalt laatste 5 wedstrijden op en telt +1.5 goals."""
    url = f"https://v3.football.api-sports.io/fixtures?team={team_id}&last=5"
    res = requests.get(url, headers=HEADERS).json()
    matches = res.get('response', [])
    if not matches: return 0
    over_15 = sum(1 for m in matches if (m['goals']['home'] or 0) + (m['goals']['away'] or 0) > 1.5)
    return over_15

def get_h2h(id_a, id_b):
    """Checkt onderlinge historie."""
    url = f"https://v3.football.api-sports.io/fixtures/headtohead?h2h={id_a}-{id_b}&last=5"
    res = requests.get(url, headers=HEADERS).json()
    matches = res.get('response', [])
    if not matches: return 50  # Neutraal als er geen historie is
    over_15 = sum(1 for m in matches if (m['goals']['home'] or 0) + (m['goals']['away'] or 0) > 1.5)
    return (over_15 / len(matches)) * 100

def get_injuries(fixture_id):
    """Haalt blessures en schorsingen op."""
    url = f"https://v3.football.api-sports.io/injuries?fixture={fixture_id}"
    res = requests.get(url, headers=HEADERS).json()
    injuries = res.get('response', [])
    if not injuries: return "✅ Volledig"
    
    # Toon de eerste 2 namen van afwezigen
    names = [i['player']['name'] for i in injuries]
    return "⚠️ " + ", ".join(names[:2])

# STREAMLIT UI
st.set_page_config(page_title="Pro Goal Analyzer", page_icon="📈", layout="wide")
st.title("📈 AI Voetbal Agent: +1.5 Goal Scouter")
st.markdown("Deze agent analyseert de vorm (L5), onderlinge historie (H2H) en afwezigen.")

if st.button('🚀 Start Dagelijkse Analyse'):
    all_results = []
    
    with st.spinner('Data ophalen en analyseren...'):
        for league_name, league_id in LEAGUES.items():
            # Haal komende 10 wedstrijden per competitie op
            url = f"https://v3.football.api-sports.io/fixtures?league={league_id}&next=10"
            fixtures = requests.get(url, headers=HEADERS).json().get('response', [])
            
            for f in fixtures:
                fixture_id = f['fixture']['id']
                h_id, h_name = f['teams']['home']['id'], f['teams']['home']['name']
                a_id, a_name = f['teams']['away']['id'], f['teams']['away']['name']
                
                # Data verzamelen
                h_l5 = get_stats(h_id)
                a_l5 = get_stats(a_id)
                h2h_p = get_h2h(h_id, a_id)
                absent = get_injuries(fixture_id)
                
                # Berekening: Gewogen gemiddelde
                # (Vorm telt voor 70% mee, H2H voor 30%)
                prob = (((h_l5/5 + a_l5/5) / 2) * 70) + (h2h_p * 0.3)
                
                all_results.append({
                    "Competitie": league_name,
                    "Wedstrijd": f"{h_name} - {a_name}",
                    "Kans %": round(prob, 1),
                    "Vorm Thuis": f"{h_l5}/5",
                    "Vorm Uit": f"{a_l5}/5",
                    "H2H Over 1.5": f"{int(h2h_p)}%",
                    "Afwezigen": absent
                })

    if all_results:
        df = pd.DataFrame(all_results)
        df = df.sort_values(by="Kans %", ascending=False)

        # Styling: Kleur de kans-kolom
        def apply_color(val):
            if val >= 85: color = '#27ae60' # Donkergroen
            elif val >= 75: color = '#2ecc71' # Lichtgroen
            elif val >= 65: color = '#f1c40f' # Geel
            else: color = '#e67e22' # Oranje
            return f'background-color: {color}; color: white; font-weight: bold'

        st.table(df.style.applymap(apply_color, subset=['Kans %']))
    else:
        st.error("Geen data gevonden. Controleer je API-key of limiet.")
