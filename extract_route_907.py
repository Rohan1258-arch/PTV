import pdfplumber
import pandas as pd
import re

# ---------- CONFIGURATION ----------
pdf_path_city = r"C:/Users/Rohan/Downloads/Case_studies/Case_studies/Transport/buses/907_To_city.pdf"
pdf_path_mitcham = r"C:/Users/Rohan/Downloads/Case_studies/Case_studies/Transport/buses/907_To_Mitcham.pdf"
output_csv = r"C:\Users\Rohan\Downloads\Route_907_Timetable_10_Stops.csv"

# Only keep these 10 stops
target_stops = [
    "King St/Lonsdale St",
    "Swanston St/Lonsdale St",
    "St Vincent’s Hospital/Victoria Pde",
    "Smith St/Victoria Pde",
    "High St/Doncaster Rd",
    "Doncaster Junction/Doncaster Rd",
    "Blackburn Rd/Doncaster Rd",
    "Tunstall Rd/Doncaster Rd",
    "Donvale Reserve/Mitcham Rd",
    "Mitcham Station/Colombo St"
]

# Regex for time like 9:49, 10:02, 12:15
time_pattern = re.compile(r"\b\d{1,2}:\d{2}\b")

# ---------- FUNCTION TO EXTRACT ----------
def extract_stops_and_times(pdf_path, direction):
    rows = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text:
                continue

            lines = text.split('\n')

            for line in lines:
                # Skip header or irrelevant lines
                if "Monday to Friday" in line or "Morning" in line or "pm pm" in line:
                    continue

                # Find first time in the line
                match = time_pattern.search(line)
                if not match:
                    continue

                # Separate stop name from times
                stop_name = line[:match.start()].strip()
                
                # Filter: keep only our target 10 stops
                if not any(stop_name.startswith(target) for target in target_stops):
                    continue

                # Extract times
                times_str = line[match.start():].strip()
                times = time_pattern.findall(times_str)

                # Assign AM or PM based on hour
                for t in times:
                    hour = int(t.split(':')[0])
                    period = "AM" if hour < 12 else "PM"

                    rows.append({
                        "Stop Name": stop_name,
                        "Direction": direction,
                        "Day": "Monday-Friday",
                        "Time": t,
                        "Period": period,
                        "Source Document": pdf_path.split("\\")[-1]
                    })
    return pd.DataFrame(rows)

# ---------- EXTRACT BOTH PDFs ----------
print("Extracting To City data...")
df_city = extract_stops_and_times(pdf_path_city, "To City")
print(f"Rows from To City: {len(df_city)}")

print("Extracting To Mitcham data...")
df_mitcham = extract_stops_and_times(pdf_path_mitcham, "To Mitcham")
print(f"Rows from To Mitcham: {len(df_mitcham)}")

# Combine both
final_df = pd.concat([df_city, df_mitcham])

# ---------- SAVE CSV ----------
final_df.to_csv(output_csv, index=False, encoding='utf-8-sig')
print(f"Final CSV saved: {output_csv}")
