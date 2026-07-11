import csv 
import json 
import os 
import sys 
import time 
import http .server 
import socketserver 
import webbrowser 
import threading 
from urllib .parse import urlparse ,parse_qs 
from datetime import datetime 
from google import genai 
from google .genai import types 
from google .genai .errors import APIError 


import openpyxl 
from openpyxl .styles import Font ,PatternFill ,Alignment ,Border ,Side 
from openpyxl .utils import get_column_letter 


SCRIPT_DIR =os .path .dirname (os .path .abspath (__file__ ))
CSV_FILEPATH =os .path .join (SCRIPT_DIR ,'alertes_fictives.csv')
ANALYZED_CSV_FILEPATH =os .path .join (SCRIPT_DIR ,'alertes_analysees.csv')
REPORT_FILEPATH =os .path .join (SCRIPT_DIR ,'rapport_triage_soc.md')
HTML_REPORT_FILEPATH =os .path .join (SCRIPT_DIR ,'rapport_triage_soc.html')
EXCEL_REPORT_FILEPATH =os .path .join (SCRIPT_DIR ,'rapport_triage_soc.xlsx')

MODEL_NAME ='gemini-3.5-flash'

def load_alerts (filepath ):

    alerts =[]
    try :
        with open (filepath ,mode ='r',encoding ='utf-8')as file :
            reader =csv .DictReader (file )
            for row in reader :
                alerts .append (row )
        return alerts 
    except FileNotFoundError :
        print (f"Erreur : Le fichier {filepath } est introuvable.")
        sys .exit (1 )

def load_analyzed_alerts (filepath ):

    alerts =[]
    if not os .path .exists (filepath ):
        return alerts 
    try :
        with open (filepath ,mode ='r',encoding ='utf-8')as file :
            reader =csv .DictReader (file )
            for row in reader :
                alerts .append (row )
        return alerts 
    except Exception as e :
        print (f"Erreur lors du chargement de l'historique : {e }")
        return alerts 

def save_analyzed_alerts (analyzed_alerts ,filepath ):

    if not analyzed_alerts :
        return 

    fieldnames =list (analyzed_alerts [0 ].keys ())
    preferred_order =["timestamp","source","type_alerte","description_brute","equipement","criticite","explication","action","mitre"]
    fieldnames =[col for col in preferred_order if col in fieldnames ]+[col for col in fieldnames if col not in preferred_order ]

    try :
        with open (filepath ,mode ='w',encoding ='utf-8',newline ='')as file :
            writer =csv .DictWriter (file ,fieldnames =fieldnames )
            writer .writeheader ()
            for row in analyzed_alerts :
                filtered_row ={k :v for k ,v in row .items ()if k in fieldnames }
                writer .writerow (filtered_row )
    except Exception as e :
        print (f"Erreur lors de l'écriture de l'historique : {e }")

def get_merged_alerts ():
    raw_alerts =load_alerts (CSV_FILEPATH )
    analyzed_alerts =load_analyzed_alerts (ANALYZED_CSV_FILEPATH )

    history_map ={}
    for a in analyzed_alerts :
        key =(a .get ("timestamp"),a .get ("source"),a .get ("type_alerte"),a .get ("description_brute"),a .get ("equipement"))
        if a .get ("criticite")not in [None ,"","À analyser","Erreur d'analyse","Erreur d'API","Erreur"]:
            history_map [key ]=a 

    merged =[]
    to_analyze =[]

    for r in raw_alerts :
        key =(r .get ("timestamp"),r .get ("source"),r .get ("type_alerte"),r .get ("description_brute"),r .get ("equipement"))
        if key in history_map :
            merged .append (history_map [key ])
        else :
            pending_alert ={
            **r ,
            "criticite": "À analyser",
            "explication": "Cliquez sur 'Lancer l'analyse' pour commencer.",
            "action": "N/A",
            "mitre": "Inconnu"
            }
            merged .append (pending_alert )
            to_analyze .append (r )

    return merged ,to_analyze 

def analyze_alerts_batch (client ,alerts_batch ):


    batch_data =[]
    for idx ,alert in enumerate (alerts_batch ):
        batch_data .append ({
        "id":idx ,
        "source":alert .get ('source',''),
        "equipement":alert .get ('equipement',''),
        "type_alerte":alert .get ('type_alerte',''),
        "description_brute":alert .get ('description_brute','')
        })

    prompt =f"""
    Tu es un analyste de niveau 2 au sein d'un SOC (Security Operations Center).
    Analyse le lot d'alertes de sécurité suivant au format JSON :
    
    {json .dumps (batch_data ,indent =2 ,ensure_ascii =False )}
    
    Tâche : 
    Pour CHAQUE alerte du lot :
    1. Classe l'alerte selon l'une de ces 3 criticités : "Critique", "À surveiller", ou "Sans suite".
    2. Rédige une explication courte (1-2 phrases maximum) compréhensible pour un client non-technicien.
    3. Propose une action recommandée immédiate (1 phrase).
    
    Répond UNIQUEMENT avec une liste JSON stricte d'objets ayant précisément ce format :
    [
      {{
        "id": <id_de_l_alerte>,
        "criticite": "<criticite>",
        "explication": "<explication>",
        "action": "<action>"
      }},
      ...
    ]
    Ne mets aucun texte avant ou après le JSON.
    """

    try :
        response =client .models .generate_content (
        model =MODEL_NAME ,
        contents =prompt ,
        config =types .GenerateContentConfig (
        response_mime_type ="application/json",
        temperature =0.1 ,
        ),
        )


        response_text = response.text.strip()
        results = json.loads(response_text)
        analyzed_batch = []
        results_map = {item["id"]: item for item in results if isinstance(item, dict) and "id" in item}

        for idx, alert in enumerate(alerts_batch):
            analysis = results_map.get(idx)
            if analysis:
                analyzed_batch.append({
                    **alert,
                    "criticite": analysis.get("criticite", "Non spécifié"),
                    "explication": analysis.get("explication", "Pas d'explication fournie."),
                    "action": analysis.get("action", "Aucune action proposée.")
                })
            else:
                analyzed_batch.append({
                    **alert,
                    "criticite": "Erreur d'analyse",
                    "explication": "L'alerte n'a pas été trouvée dans le retour du LLM.",
                    "action": "Analyse manuelle requise."
                })
        return analyzed_batch

    except json.JSONDecodeError:
        return [{**alert, "criticite": "Erreur d'analyse", "explication": "Le LLM n'a pas renvoyé un format JSON de liste valide pour ce lot.", "action": "Analyse manuelle requise."} for alert in alerts_batch]
    except APIError as e:
        if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
            err_msg = "quota atteint"
            action_msg = "Attendre ou passer à un plan payant."
        else:
            err_msg = f"Erreur de communication avec l'API: {str(e)}"
            action_msg = "Vérifier la connexion ou la clé API."
        return [{**alert, "criticite": "Erreur d'API", "explication": err_msg, "action": action_msg} for alert in alerts_batch]
    except Exception as e:
        return [{**alert, "criticite": "Erreur", "explication": f"Erreur inattendue: {str(e)}", "action": "Analyse manuelle requise."} for alert in alerts_batch]

def generate_markdown_report (analyzed_alerts ,filepath ):


    critiques =[a for a in analyzed_alerts if a .get ('criticite')=='Critique']
    a_surveiller =[a for a in analyzed_alerts if a .get ('criticite')=='À surveiller']
    sans_suite =[a for a in analyzed_alerts if a .get ('criticite')=='Sans suite']
    erreurs =[a for a in analyzed_alerts if 'Erreur'in a .get ('criticite','')]

    with open (filepath ,mode ='w',encoding ='utf-8')as f :

        f .write (f"# 🛡️ Rapport de Triage Automatisé SOC\n")
        f .write (f"*Généré le : {datetime .now ().strftime ('%Y-%m-%d %H:%M:%S')}*\n\n")

        f .write ("## 📊 Résumé Exécutif\n")
        f .write (f"- **Total des alertes traitées :** {len (analyzed_alerts )}\n")
        f .write (f"- **🔴 Critiques :** {len (critiques )}\n")
        f .write (f"- **🟠 À surveiller :** {len (a_surveiller )}\n")
        f .write (f"- **🟢 Sans suite :** {len (sans_suite )}\n")
        if erreurs :
            f .write (f"- **⚠️ Erreurs d'analyse :** {len (erreurs )}\n")


        f .write ("\n## 🔴 Alertes Critiques (Action Immédiate Requise)\n")
        if not critiques :
            f .write ("*Aucune alerte critique détectée.*\n")
        for a in critiques :
            f .write (f"### 🚨 [{a ['equipement']}] {a ['type_alerte']}\n")
            f .write (f"- **Explication client :** {a ['explication']}\n")
            f .write (f"- **Action recommandée :** {a ['action']}\n")
            f .write (f"- **Détails techniques :** `{a ['description_brute']}`\n\n")


        f .write ("\n## 🟠 Alertes À Surveiller\n")
        for a in a_surveiller :
            f .write (f"- **[{a ['equipement']}]** {a ['explication']} *(Action: {a ['action']})*\n")

def generate_html_report (analyzed_alerts ,filepath ):

    critiques =sum (1 for a in analyzed_alerts if a .get ('criticite')=='Critique')
    a_surveiller =sum (1 for a in analyzed_alerts if a .get ('criticite')=='À surveiller')
    sans_suite =sum (1 for a in analyzed_alerts if a .get ('criticite')=='Sans suite')
    erreurs =sum (1 for a in analyzed_alerts if 'Erreur'in a .get ('criticite',''))

    timestamp_str =datetime .now ().strftime ('%d/%m/%Y %H:%M:%S')


    json_data =[]
    for a in analyzed_alerts :
        json_data .append ({
        "timestamp":a .get ("timestamp",""),
        "source":a .get ("source",""),
        "type_alerte":a .get ("type_alerte",""),
        "description_brute":a .get ("description_brute",""),
        "equipement":a .get ("equipement",""),
        "criticite":a .get ("criticite","Non spécifié"),
        "explication":a .get ("explication",""),
        "action":a .get ("action",""),
        "mitre":a .get ("mitre","Inconnu")
        })
    alerts_json =json .dumps (json_data ,ensure_ascii =False )

    html_content =f"""<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dashboard Triage SOC</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js"></script>
    <style>
        :root {{
            --bg-color: #0f172a;
            --card-bg: #1e293b;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --critical: #ef4444;
            --warning: #f97316;
            --info: #10b981;
            --error: #a855f7;
            --border: #334155;
        }}
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: 'Outfit', sans-serif;
            background-color: var(--bg-color);
            color: var(--text-main);
            line-height: 1.5;
            padding: 2rem;
        }}
        .header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 2rem;
            border-bottom: 1px solid var(--border);
            padding-bottom: 1.5rem;
            flex-wrap: wrap;
            gap: 1rem;
        }}
        .header h1 {{
            font-size: 2.2rem;
            font-weight: 700;
            background: linear-gradient(135deg, #38bdf8, #818cf8);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }}
        .timestamp {{
            font-size: 0.9rem;
            color: var(--text-muted);
        }}
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2.5rem;
        }}
        .stat-card {{
            background-color: var(--card-bg);
            border-radius: 12px;
            padding: 1.5rem;
            border: 1px solid var(--border);
            position: relative;
            overflow: hidden;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }}
        .stat-card:hover {{
            transform: translateY(-2px);
            box-shadow: 0 10px 20px -10px rgba(0, 0, 0, 0.5);
        }}
        .stat-card::after {{
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            width: 4px;
            height: 100%;
        }}
        .stat-card.total::after {{ background-color: var(--text-muted); }}
        .stat-card.critical::after {{ background-color: var(--critical); }}
        .stat-card.warning::after {{ background-color: var(--warning); }}
        .stat-card.info::after {{ background-color: var(--info); }}
        .stat-card.error::after {{ background-color: var(--error); }}
        
        .stat-label {{
            font-size: 0.9rem;
            color: var(--text-muted);
            font-weight: 600;
            text-transform: uppercase;
        }}
        .stat-value {{
            font-size: 2.5rem;
            font-weight: 700;
            margin-top: 0.5rem;
        }}
        .controls {{
            display: flex;
            gap: 1rem;
            margin-bottom: 1.5rem;
            flex-wrap: wrap;
            align-items: center;
        }}
        .search-box {{
            flex: 1;
            min-width: 250px;
            position: relative;
        }}
        .search-box input {{
            width: 100%;
            padding: 0.75rem 1rem;
            border-radius: 8px;
            background-color: var(--card-bg);
            border: 1px solid var(--border);
            color: var(--text-main);
            font-size: 1rem;
            outline: none;
            transition: border-color 0.2s;
        }}
        .search-box input:focus {{
            border-color: #38bdf8;
        }}
        .date-filter-group {{
            display: flex;
            align-items: center;
            gap: 0.5rem;
            background-color: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 0.5rem 1rem;
        }}
        .date-filter-group label {{
            font-size: 0.85rem;
            font-weight: 600;
            color: var(--text-muted);
            text-transform: uppercase;
        }}
        .date-filter-group input {{
            background: transparent;
            border: none;
            color: var(--text-main);
            font-family: inherit;
            font-size: 0.95rem;
            outline: none;
        }}
        .date-filter-group input::-webkit-calendar-picker-indicator {{
            filter: invert(1);
            cursor: pointer;
        }}
        .filter-buttons {{
            display: flex;
            gap: 0.5rem;
        }}
        .btn {{
            padding: 0.75rem 1.25rem;
            border-radius: 8px;
            background-color: var(--card-bg);
            border: 1px solid var(--border);
            color: var(--text-main);
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s;
        }}
        .btn:hover, .btn.active {{
            background-color: #38bdf8;
            color: var(--bg-color);
            border-color: #38bdf8;
        }}
        .btn-action {{
            background: linear-gradient(135deg, #38bdf8, #818cf8);
            color: #0f172a;
            border: none;
            font-size: 1rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }}
        .btn-action:hover {{
            background: linear-gradient(135deg, #0ea5e9, #6366f1);
            color: #ffffff;
            transform: scale(1.03);
        }}
        .btn-action:disabled {{
            opacity: 0.6;
            cursor: not-allowed;
            transform: none;
        }}
        .table-container {{
            background-color: var(--card-bg);
            border-radius: 12px;
            border: 1px solid var(--border);
            overflow: hidden;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            text-align: left;
        }}
        th, td {{
            padding: 1rem 1.5rem;
            border-bottom: 1px solid var(--border);
        }}
        th {{
            background-color: rgba(255, 255, 255, 0.02);
            color: var(--text-muted);
            font-weight: 600;
            text-transform: uppercase;
            font-size: 0.85rem;
        }}
        tr:last-child td {{
            border-bottom: none;
        }}
        tr:hover td {{
            background-color: rgba(255, 255, 255, 0.01);
        }}
        .badge {{
            display: inline-block;
            padding: 0.25rem 0.75rem;
            border-radius: 9999px;
            font-size: 0.8rem;
            font-weight: 700;
            text-transform: uppercase;
        }}
        .badge.critical {{
            background-color: rgba(239, 68, 68, 0.15);
            color: var(--critical);
            border: 1px solid rgba(239, 68, 68, 0.3);
        }}
        .badge.warning {{
            background-color: rgba(249, 115, 22, 0.15);
            color: var(--warning);
            border: 1px solid rgba(249, 115, 22, 0.3);
        }}
        .badge.info {{
            background-color: rgba(16, 185, 129, 0.15);
            color: var(--info);
            border: 1px solid rgba(16, 185, 129, 0.3);
        }}
        .badge.error {{
            background-color: rgba(168, 85, 247, 0.15);
            color: var(--error);
            border: 1px solid rgba(168, 85, 247, 0.3);
        }}
        .badge.pending {{
            background-color: rgba(148, 163, 184, 0.15);
            color: var(--text-muted);
            border: 1px solid rgba(148, 163, 184, 0.3);
        }}
        .mitre-tag {{
            font-family: monospace;
            background-color: rgba(255, 255, 255, 0.05);
            padding: 0.15rem 0.4rem;
            border-radius: 4px;
            border: 1px solid var(--border);
            font-size: 0.85rem;
        }}
        .action-box {{
            background-color: rgba(255, 255, 255, 0.02);
            border-left: 3px solid #38bdf8;
            padding: 0.5rem 0.75rem;
            border-radius: 0 6px 6px 0;
            font-size: 0.9rem;
        }}
        .loading-overlay {{
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(15, 23, 42, 0.85);
            display: none;
            justify-content: center;
            align-items: center;
            flex-direction: column;
            z-index: 1000;
            backdrop-filter: blur(8px);
        }}
        .spinner {{
            width: 50px;
            height: 50px;
            border: 5px solid var(--border);
            border-top: 5px solid #38bdf8;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin-bottom: 1.5rem;
        }}
        @keyframes spin {{
            0% {{ transform: rotate(0deg); }}
            100% {{ transform: rotate(360deg); }}
        }}
        .loading-text {{
            font-size: 1.2rem;
            font-weight: 600;
            color: #38bdf8;
        }}
    </style>
</head>
<body>
    <div class="loading-overlay" id="loadingOverlay">
        <div class="spinner"></div>
        <div class="loading-text" id="loadingText">Analyse des alertes avec Gemini 3.5 en cours...</div>
    </div>

    <div class="header">
        <h1>🛡️ Dashboard Triage Automatisé SOC</h1>
        <div style="display: flex; align-items: center; gap: 1.5rem; flex-wrap: wrap;">
            <button id="runBtn" class="btn btn-action" onclick="runAnalysis()">
                <span id="btnIcon">⚡</span>
                <span id="btnText">Lancer l'analyse</span>
            </button>
            <button id="exportBtn" class="btn" style="background-color: #10b981; color: #ffffff; border: none; display: flex; align-items: center; gap: 0.5rem;" onclick="exportToExcel()">
                <span>📊</span>
                <span>Exporter en Excel</span>
            </button>
            <div class="timestamp" id="generationTimestamp">Généré le {timestamp_str }</div>
        </div>
    </div>

    <div class="stats-grid">
        <div class="stat-card total">
            <div class="stat-label">Total Alertes</div>
            <div class="stat-value">{len (analyzed_alerts )}</div>
        </div>
        <div class="stat-card critical">
            <div class="stat-label">🔴 Critiques</div>
            <div class="stat-value">{critiques }</div>
        </div>
        <div class="stat-card warning">
            <div class="stat-label">🟠 À Surveiller</div>
            <div class="stat-value">{a_surveiller }</div>
        </div>
        <div class="stat-card info">
            <div class="stat-label">🟢 Sans Suite</div>
            <div class="stat-value">{sans_suite }</div>
        </div>
        <div class="stat-card error">
            <div class="stat-label">⚠️ Quota/Erreurs</div>
            <div class="stat-value">{erreurs }</div>
        </div>
    </div>

    <div class="controls">
        <div class="search-box">
            <input type="text" id="searchInput" placeholder="Rechercher un équipement, type d'alerte, explication..." oninput="filterData()">
        </div>
        <div class="date-filter-group">
            <label for="startDate">Début</label>
            <input type="date" id="startDate" onchange="filterData()">
        </div>
        <div class="date-filter-group">
            <label for="endDate">Fin</label>
            <input type="date" id="endDate" onchange="filterData()">
        </div>
        <div class="filter-buttons">
            <button class="btn active" onclick="filterCriticite('TOUT', this)">Toutes</button>
            <button class="btn" onclick="filterCriticite('Critique', this)">Critiques</button>
            <button class="btn" onclick="filterCriticite('À surveiller', this)">À surveiller</button>
            <button class="btn" onclick="filterCriticite('Sans suite', this)">Sans suite</button>
            <button class="btn" onclick="filterCriticite('Erreur', this)">Erreurs</button>
        </div>
    </div>

    <div class="table-container">
        <table>
            <thead>
                <tr>
                    <th>Équipement / Source</th>
                    <th>Type Alerte</th>
                    <th>MITRE ATT&CK</th>
                    <th>Criticité</th>
                    <th>Explication client</th>
                    <th>Action Recommandée</th>
                </tr>
            </thead>
            <tbody id="alertsTableBody">
                <!-- Les lignes seront insérées dynamiquement par Javascript -->
            </tbody>
        </table>
    </div>

    <script>
        const alertsData = {alerts_json };
        let currentFilter = 'TOUT';

        function getBadgeClass(criticite) {{
            if (criticite === 'Critique') return 'critical';
            if (criticite === 'À surveiller') return 'warning';
            if (criticite === 'Sans suite') return 'info';
            if (criticite === 'À analyser') return 'pending';
            return 'error';
        }}

        function displayAlerts(alerts) {{
            const tbody = document.getElementById('alertsTableBody');
            tbody.innerHTML = '';
            
            if (alerts.length === 0) {{
                tbody.innerHTML = `<tr><td colspan="6" style="text-align: center; color: var(--text-muted); padding: 2rem;">Aucune alerte correspondante</td></tr>`;
                return;
            }}

            alerts.forEach(a => {{
                const tr = document.createElement('tr');
                tr.innerHTML = `
                    <td>
                        <strong>${{a.equipement || 'Inconnu'}}</strong><br>
                        <small style="color: var(--text-muted);">${{a.source || 'N/A'}}</small>
                    </td>
                    <td>${{a.type_alerte || 'N/A'}}</td>
                    <td><span class="mitre-tag">${{a.mitre || 'N/A'}}</span></td>
                    <td><span class="badge ${{getBadgeClass(a.criticite)}}">${{a.criticite || 'N/A'}}</span></td>
                    <td style="max-width: 300px;">${{a.explication || 'N/A'}}</td>
                    <td style="max-width: 250px;"><div class="action-box">${{a.action || 'N/A'}}</div></td>
                `;
                tbody.appendChild(tr);
            }});
        }}

        function filterCriticite(criticite, btnElement) {{
            currentFilter = criticite;
            
            document.querySelectorAll('.filter-buttons .btn').forEach(btn => {{
                btn.classList.remove('active');
            }});
            btnElement.classList.add('active');
            
            filterData();
        }}

        function filterData() {{
            const searchQuery = document.getElementById('searchInput').value.toLowerCase();
            const startDateVal = document.getElementById('startDate').value;
            const endDateVal = document.getElementById('endDate').value;
            
            const filtered = alertsData.filter(a => {{
                let matchesCriticite = true;
                if (currentFilter !== 'TOUT') {{
                    if (currentFilter === 'Erreur') {{
                        matchesCriticite = a.criticite.includes('Erreur') || a.criticite.includes('API');
                    }} else {{
                        matchesCriticite = a.criticite === currentFilter;
                    }}
                }}

                // Filtre par date
                let matchesDate = true;
                if (a.timestamp) {{
                    const alertDateStr = a.timestamp.substring(0, 10); // 'YYYY-MM-DD'
                    if (startDateVal && alertDateStr < startDateVal) {{
                        matchesDate = false;
                    }}
                    if (endDateVal && alertDateStr > endDateVal) {{
                        matchesDate = false;
                    }}
                }}

                const matchesSearch = 
                    (a.equipement && a.equipement.toLowerCase().includes(searchQuery)) ||
                    (a.source && a.source.toLowerCase().includes(searchQuery)) ||
                    (a.type_alerte && a.type_alerte.toLowerCase().includes(searchQuery)) ||
                    (a.explication && a.explication.toLowerCase().includes(searchQuery)) ||
                    (a.mitre && a.mitre.toLowerCase().includes(searchQuery));

                return matchesCriticite && matchesDate && matchesSearch;
            }});

            displayAlerts(filtered);
        }}

        async function runAnalysis() {{
            const overlay = document.getElementById('loadingOverlay');
            const runBtn = document.getElementById('runBtn');
            overlay.style.display = 'flex';
            runBtn.disabled = true;
            
            try {{
                const response = await fetch('/api/analyze', {{ method: 'POST' }});
                if (!response.ok) throw new Error('Erreur réseau ou réponse de l\\'API.');
                const data = await response.json();
                
                alertsData.length = 0;
                alertsData.push(...data.alerts);
                
                document.querySelector('.stat-card.total .stat-value').textContent = data.stats.total;
                document.querySelector('.stat-card.critical .stat-value').textContent = data.stats.critical;
                document.querySelector('.stat-card.warning .stat-value').textContent = data.stats.warning;
                document.querySelector('.stat-card.info .stat-value').textContent = data.stats.info;
                document.querySelector('.stat-card.error .stat-value').textContent = data.stats.error;
                
                document.getElementById('generationTimestamp').textContent = `Généré le ${{data.timestamp}}`;
                
                filterData();
            }} catch (err) {{
                console.error(err);
                alert('Erreur pendant l\\'analyse : ' + err.message);
            }} finally {{
                overlay.style.display = 'none';
                runBtn.disabled = false;
            }}
        }}

        function exportToExcel() {{
            const searchQuery = encodeURIComponent(document.getElementById('searchInput').value);
            const criticiteFilter = encodeURIComponent(currentFilter);
            const startDate = encodeURIComponent(document.getElementById('startDate').value);
            const endDate = encodeURIComponent(document.getElementById('endDate').value);
            window.location.href = `/api/export-excel?search=${{searchQuery}}&criticite=${{criticiteFilter}}&start_date=${{startDate}}&end_date=${{endDate}}`;
        }}

        // Initialisation
        displayAlerts(alertsData);
    </script>
</body>
</html>
"""
    with open (filepath ,mode ='w',encoding ='utf-8')as f :
        f .write (html_content )

def export_to_excel_styled (analyzed_alerts ,filepath ):

    wb =openpyxl .Workbook ()
    ws =wb .active 
    ws .title ="Rapport Triage SOC"


    ws .views .sheetView [0 ].showGridLines =True 


    font_family ="Segoe UI"

    header_fill =PatternFill (start_color ="1F4E78",end_color ="1F4E78",fill_type ="solid")
    header_font =Font (name =font_family ,size =11 ,bold =True ,color ="FFFFFF")

    font_normal =Font (name =font_family ,size =10 )
    font_bold =Font (name =font_family ,size =10 ,bold =True )

    border_thin =Border (
    left =Side (style ='thin',color ='D9D9D9'),
    right =Side (style ='thin',color ='D9D9D9'),
    top =Side (style ='thin',color ='D9D9D9'),
    bottom =Side (style ='thin',color ='D9D9D9')
    )


    fill_critique =PatternFill (start_color ="FCE4D6",end_color ="FCE4D6",fill_type ="solid")
    fill_surveiller =PatternFill (start_color ="FFF2CC",end_color ="FFF2CC",fill_type ="solid")
    fill_sans_suite =PatternFill (start_color ="E2EFDA",end_color ="E2EFDA",fill_type ="solid")


    align_center =Alignment (horizontal ="center",vertical ="center")
    align_left =Alignment (horizontal ="left",vertical ="center")
    align_wrap =Alignment (horizontal ="left",vertical ="top",wrap_text =True )


    headers =[
    "Horodatage (UTC)","Source","Type d'Alerte","Équipement cible",
    "Criticité","Explication Client (Vulgarisée)","Action Recommandée","MITRE ATT&CK"
    ]


    for col_num ,header_title in enumerate (headers ,1 ):
        cell =ws .cell (row =1 ,column =col_num )
        cell .value =header_title 
        cell .fill =header_fill 
        cell .font =header_font 
        cell .alignment =align_center 
        cell .border =border_thin 

    ws .row_dimensions [1 ].height =28 


    for row_num ,alert in enumerate (analyzed_alerts ,2 ):
        ts =alert .get ("timestamp","")
        dt_val =None 
        if ts :
            try :

                ts_clean =ts .replace ("Z","+00:00")
                dt_utc =datetime .fromisoformat (ts_clean )

                dt_local =dt_utc .astimezone ()

                dt_val =dt_local .replace (tzinfo =None )
            except Exception :
                dt_val =ts 
        else :
            dt_val =""

        data =[
        dt_val ,
        alert .get ("source",""),
        alert .get ("type_alerte",""),
        alert .get ("equipement",""),
        alert .get ("criticite","Non spécifié"),
        alert .get ("explication",""),
        alert .get ("action",""),
        alert .get ("mitre","Inconnu")
        ]

        ws .row_dimensions [row_num ].height =35 

        for col_num ,val in enumerate (data ,1 ):
            cell =ws .cell (row =row_num ,column =col_num )
            cell .value =val 
            cell .font =font_normal 
            cell .border =border_thin 

            if col_num in [1 ,2 ,4 ]:
                cell .alignment =align_center 
                if col_num ==1 and isinstance (val ,datetime ):
                    cell .number_format ='dd/mm/yyyy hh:mm:ss'
            elif col_num in [3 ,8 ]:
                cell .alignment =align_left 
            elif col_num in [6 ,7 ]:
                cell .alignment =align_wrap 
            elif col_num ==5 :
                cell .alignment =align_center 
                cell .font =font_bold 
                crit =str (val ).strip ()
                if crit =="Critique":
                    cell .fill =fill_critique 
                elif crit =="À surveiller":
                    cell .fill =fill_surveiller 
                elif crit =="Sans suite":
                    cell .fill =fill_sans_suite 


    for col in ws .columns :
        col_letter =get_column_letter (col [0 ].column )
        max_len =0 
        for cell in col :
            val_str =str (cell .value or '')
            lines =val_str .split ('\n')
            for line in lines :
                if len (line )>max_len :
                    max_len =len (line )
        col_num =col [0 ].column 
        if col_num in [6 ,7 ]:
            ws .column_dimensions [col_letter ].width =45 
        elif col_num ==4 :
            ws .column_dimensions [col_letter ].width =20 
        else :
            ws .column_dimensions [col_letter ].width =max (max_len +4 ,12 )

    wb .save (filepath )

class DashboardHandler (http .server .SimpleHTTPRequestHandler ):
    def do_GET (self ):
        url_path =urlparse (self .path ).path 
        if url_path =='/'or url_path =='/index.html':
            self .send_response (200 )
            self .send_header ('Content-type','text/html; charset=utf-8')
            self .end_headers ()
            with open (HTML_REPORT_FILEPATH ,'rb')as f :
                self .wfile .write (f .read ())
        elif url_path =='/api/export-excel':
            try :

                parsed_url =urlparse (self .path )
                query_params =parse_qs (parsed_url .query )

                search_query =query_params .get ("search",[""])[0 ].lower ()
                criticite_filter =query_params .get ("criticite",["TOUT"])[0 ]
                start_date =query_params .get ("start_date",[""])[0 ]
                end_date =query_params .get ("end_date",[""])[0 ]

                merged_alerts ,_ =get_merged_alerts ()


                filtered_alerts =[]
                for a in merged_alerts :

                    matches_criticite =True 
                    if criticite_filter !="TOUT":
                        crit =a .get ("criticite","")
                        if criticite_filter =="Erreur":
                            matches_criticite ="Erreur"in crit or "API"in crit 
                        else :
                            matches_criticite =crit ==criticite_filter 


                    matches_date =True 
                    alert_time =a .get ("timestamp","")
                    if alert_time :
                        alert_date_str =alert_time [:10 ]
                        if start_date and alert_date_str <start_date :
                            matches_date =false if False else False 
                            matches_date =False 
                        if end_date and alert_date_str >end_date :
                            matches_date =False 


                    matches_search =True 
                    if search_query :
                        equip =a .get ("equipement","").lower ()
                        src =a .get ("source","").lower ()
                        typ =a .get ("type_alerte","").lower ()
                        expl =a .get ("explication","").lower ()
                        mit =a .get ("mitre","").lower ()

                        matches_search =(
                        search_query in equip or 
                        search_query in src or 
                        search_query in typ or 
                        search_query in expl or 
                        search_query in mit 
                        )

                    if matches_criticite and matches_date and matches_search :
                        filtered_alerts .append (a )

                export_to_excel_styled (filtered_alerts ,EXCEL_REPORT_FILEPATH )
                self .send_response (200 )
                self .send_header ('Content-type','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                self .send_header ('Content-Disposition','attachment; filename="rapport_alertes_soc.xlsx"')
                self .end_headers ()
                with open (EXCEL_REPORT_FILEPATH ,'rb')as f :
                    self .wfile .write (f .read ())
            except Exception as e :
                self .send_response (500 )
                self .send_header ('Content-type','text/plain; charset=utf-8')
                self .end_headers ()
                self .wfile .write (f"Erreur lors de la génération Excel: {e }".encode ('utf-8'))
        else :
            super ().do_GET ()

    def do_POST (self ):
        if self .path =='/api/analyze':
            try :

                merged_alerts ,to_analyze =get_merged_alerts ()

                if to_analyze :
                    print (f"Analyse de {len (to_analyze )} nouvelles alertes...")
                    client =genai .Client (api_key ="")

                    BATCH_SIZE =10 
                    newly_analyzed =[]
                    for i in range (0 ,len (to_analyze ),BATCH_SIZE ):
                        batch =to_analyze [i :i +BATCH_SIZE ]
                        results =analyze_alerts_batch (client ,batch )
                        newly_analyzed .extend (results )


                    new_analysis_map ={}
                    for a in newly_analyzed :
                        key =(a .get ("timestamp"),a .get ("source"),a .get ("type_alerte"),a .get ("description_brute"),a .get ("equipement"))
                        new_analysis_map [key ]=a 

                    final_alerts =[]
                    for a in merged_alerts :
                        key =(a .get ("timestamp"),a .get ("source"),a .get ("type_alerte"),a .get ("description_brute"),a .get ("equipement"))
                        if key in new_analysis_map :
                            final_alerts .append (new_analysis_map [key ])
                        else :
                            final_alerts .append (a )
                else :
                    print ("Aucune nouvelle alerte à analyser. Réutilisation de l'historique complet.")
                    final_alerts =merged_alerts 


                save_analyzed_alerts (final_alerts ,ANALYZED_CSV_FILEPATH )


                generate_markdown_report (final_alerts ,REPORT_FILEPATH )
                generate_html_report (final_alerts ,HTML_REPORT_FILEPATH )


                critiques =sum (1 for a in final_alerts if a .get ('criticite')=='Critique')
                a_surveiller =sum (1 for a in final_alerts if a .get ('criticite')=='À surveiller')
                sans_suite =sum (1 for a in final_alerts if a .get ('criticite')=='Sans suite')
                erreurs =sum (1 for a in final_alerts if 'Erreur'in a .get ('criticite',''))

                response_data ={
                "timestamp":datetime .now ().strftime ('%d/%m/%Y %H:%M:%S'),
                "stats":{
                "total":len (final_alerts ),
                "critical":critiques ,
                "warning":a_surveiller ,
                "info":sans_suite ,
                "error":erreurs 
                },
                "alerts":final_alerts 
                }

                self .send_response (200 )
                self .send_header ('Content-type','application/json; charset=utf-8')
                self .end_headers ()
                self .wfile .write (json .dumps (response_data ,ensure_ascii =False ).encode ('utf-8'))
            except Exception as e :
                self .send_response (500 )
                self .send_header ('Content-type','application/json')
                self .end_headers ()
                self .wfile .write (json .dumps ({"error":str (e )}).encode ('utf-8'))
        else :
            self .send_response (404 )
            self .end_headers ()

def main ():
    PORT =8000 


    print ("Génération du tableau de bord HTML...")
    merged_alerts ,_ =get_merged_alerts ()
    generate_html_report (merged_alerts ,HTML_REPORT_FILEPATH )

    print (f"\nDémarrage du serveur du Dashboard SOC sur http://localhost:{PORT }")

    socketserver .TCPServer .allow_reuse_address =True 
    with socketserver .TCPServer (("",PORT ),DashboardHandler )as httpd :
        def open_browser ():
            time .sleep (1 )
            webbrowser .open (f"http://localhost:{PORT }")

        threading .Thread (target =open_browser ,daemon =True ).start ()

        try :
            print ("Prêt à recevoir les requêtes. Appuyez sur Ctrl+C pour arrêter.")
            httpd .serve_forever ()
        except KeyboardInterrupt :
            print ("\nArrêt du serveur.")
            httpd .shutdown ()

if __name__ =="__main__":
    main ()