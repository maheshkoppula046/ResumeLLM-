# 🤖 CV Sorter — LLM-Powered Resume Ranking CLI

A command-line tool that automatically ranks and scores candidate resumes
against a job description using **Claude AI (Anthropic)**. Built for HR
teams, recruiters, and engineering managers who want fast, explainable
shortlisting.

---

## 📁 Project Structure

```
cv_sorter/
├── main.py              ← CLI entry point (all commands live here)
├── requirements.txt     ← Python dependencies
├── src/
│   ├── parser.py        ← PDF/DOCX/TXT text extraction
│   ├── matcher.py       ← Claude API: JD parsing + resume scoring
│   └── exporter.py      ← Save results to JSON / CSV
├── resumes/             ← Put candidate resumes here (.pdf/.docx/.txt)
├── jobs/                ← Put job descriptions here
└── results/             ← Exported results land here (auto-created)
```

---

## ⚙️ Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Set your Anthropic API key
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

Get a key at: https://console.anthropic.com

---

## 🚀 Commands

### `sort` — Main command: rank resumes against a job
```bash
python main.py sort --resumes ./resumes --job ./jobs/jd.txt
```

**All options:**
```
--resumes / -r   Folder with resumes (.pdf, .docx, .txt)   [required]
--job     / -j   Job description file                       [required]
--top     / -t   Show only top N results                    [optional]
--detail  / -d   Show full per-candidate breakdown          [optional]
--export  / -e   Export: json | csv | both                  [optional]
--output-dir/-o  Where to save exports (default: results/)  [optional]
```

**Examples:**
```bash
# Basic ranking
python main.py sort -r ./resumes -j ./jobs/backend_dev.pdf

# Top 3 with full breakdown
python main.py sort -r ./resumes -j ./jobs/jd.txt --top 3 --detail

# Export to JSON and CSV
python main.py sort -r ./resumes -j ./jobs/jd.txt --export both

# All options combined
python main.py sort -r ./resumes -j ./jobs/jd.txt --top 5 --detail --export both --output-dir ./output
```

---

### `demo` — Run with built-in sample data
```bash
python main.py demo
```
Creates 3 sample resumes + 1 job description in `demo_data/`, then runs
the full pipeline. Great for verifying your setup works end-to-end.

---

### `inspect` — View a previously saved JSON result
```bash
python main.py inspect results/Software_Engineer_20240101_120000.json
python main.py inspect results/myresult.json --top 3
```

---

## 📊 What You See

### Ranking Table
| Rank | Candidate | File | Overall | Skills | Experience | Education |
|------|-----------|------|---------|--------|------------|-----------|
| 🥇 | Carol Lee | carol.pdf | ████ 91 | ████ 95 | ████ 88 | ████ 90 |
| 🥈 | Alice Johnson | alice.docx | ████ 78 | ████ 80 | ████ 82 | ████ 70 |

### Detail View (`--detail`)
Shows per-candidate:
- ✓ Matched skills  /  ✗ Missing skills
- Strengths (bullet points)
- Weaknesses
- Hiring recommendation paragraph

### Exports
- **JSON** — Full structured data (all scores, skills, summaries)
- **CSV** — Spreadsheet-friendly summary for easy sharing

---

## 🧠 How It Works

```
1. Parse JD     →  Claude reads the job description, extracts:
                   required skills, experience, education, keywords

2. Parse CVs    →  PyMuPDF / python-docx extracts text from each
                   resume file in the folder

3. Score CVs    →  Claude scores each resume (0–100) across:
                   • Skills match (40% weight)
                   • Experience fit (35% weight)
                   • Education match (25% weight)

4. Rank & Show  →  Sort by overall score, display rich CLI table
                   with optional per-candidate detail breakdown

5. Export       →  Save full results as JSON and/or CSV
```

---

## 📂 Supported File Formats

| Format | Resumes | Job Descriptions |
|--------|---------|-----------------|
| `.pdf` | ✅ | ✅ |
| `.docx`| ✅ | ✅ |
| `.txt` | ✅ | ✅ |

---

## 💡 Tips

- **Resumes folder**: Just drop all candidate files in one folder — mixed formats are fine.
- **Job description**: Can be a text file, a PDF, or a Word doc.
- **Score interpretation**: 75+ = strong hire, 50–74 = possible, <50 = weak fit.
- **API cost**: Each resume scoring call uses ~1000 tokens. 10 resumes ≈ $0.01–0.03.
- **Privacy**: Resume text is sent to Anthropic's API. For local/private use, swap `matcher.py` to use Ollama with Llama 3.

---

## 🔒 Local / Offline Mode (Ollama)

To run fully locally without sending data to Anthropic:

1. Install [Ollama](https://ollama.com) and pull a model:
   ```bash
   ollama pull llama3
   ```

2. In `src/matcher.py`, replace the API calls with Ollama:
   ```python
   import ollama
   response = ollama.chat(model='llama3', messages=[{'role': 'user', 'content': prompt}])
   raw = response['message']['content']
   ```

---

## 📝 License
MIT — free to use, modify, and distribute.
