import pdfplumber
import pandas as pd
import re

# ---------- CONFIGURATION ----------
pdf_tram_stkilda = r"C:\Users\Rohan\Downloads\Case_studies\Case_studies\Transport\Trams\96_To_stkildabeach - Copy.pdf"
pdf_tram_eastbrunswick = r"C:\Users\Rohan\Downloads\Case_studies\Case_studies\Transport\Trams\96_To_eastbrunswick - Copy.pdf"
output_csv = r"C:\Users\Rohan\Downloads\Route_96_Tram_Timetable_10_Stops.csv"

# Simplified keywords for flexible matching
target_stops = [
    "Belford",
    "Luna Park",
    "St Kilda Station",
    "Middle Park",
    "South Melbourne Station",
    "Clarendon",
    "Southern Cross",
    "Elizabeth St",
    "Melbourne Museum",
    "Blyth"
]

# Regex for time like 8:20, 12:05
time_pattern = re.compile(r"\b\d{1,2}:\d{2}\b")

# ---------- EXTRACTION FUNCTION ----------
def extract_tram_times(pdf_path, direction):
    rows = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text:
                continue

            lines = text.split('\n')
            for line in lines:
                # Skip headers or irrelevant lines
                if "Service Information" in line or "Melbourne" in line and "Station" not in line:
                    continue

                # Find first time in the line
                match = time_pattern.search(line)
                if not match:
                    continue

                # Separate stop name from timetable times
                stop_name = line[:match.start()].strip()

                # Keep only lines containing any target keyword
                if not any(keyword.lower() in stop_name.lower() for keyword in target_stops):
                    continue

                # Extract times
                times_str = line[match.start():].strip()
                times = time_pattern.findall(times_str)

                # Assign AM or PM
                for t in times:
                    hour = int(t.split(':')[0])
                    period = "AM" if hour < 12 else "PM"

                    rows.append({
                        "Stop Name": stop_name,
                        "Direction": direction,
                        "Day": "Saturday",  # You can change this if needed
                        "Time": t,
                        "Period": period,
                        "Source Document": pdf_path.split("\\")[-1]
                    })
    return pd.DataFrame(rows)

# ---------- RUN EXTRACTION ----------
print("Extracting St Kilda Beach direction...")
df_stkilda = extract_tram_times(pdf_tram_stkilda, "To St Kilda Beach")
print(f"Rows from St Kilda Beach PDF: {len(df_stkilda)}")

print("Extracting East Brunswick direction...")
df_eastbrunswick = extract_tram_times(pdf_tram_eastbrunswick, "To East Brunswick")
print(f"Rows from East Brunswick PDF: {len(df_eastbrunswick)}")

# Combine both directions
final_df = pd.concat([df_stkilda, df_eastbrunswick])

# ---------- SAVE TO CSV ----------
final_df.to_csv(output_csv, index=False, encoding='utf-8-sig')
print(f"Final CSV saved successfully at: {output_csv}")
