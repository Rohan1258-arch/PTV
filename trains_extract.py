import pdfplumber
import pandas as pd
import re

# ---------- CONFIGURATION ----------
pdf_train_lilydale = r"C:\Users\Rohan\Downloads\Case_studies\Case_studies\Transport\trains\Lilydale(To_Lilydale).pdf"
pdf_train_city = r"C:\Users\Rohan\Downloads\Case_studies\Case_studies\Transport\trains\Lilydale(To_city).pdf"
output_csv = r"C:\Users\Rohan\Downloads\Lilydale_Train_Timetable_10_Stops.csv"

# Target stops (10 major ones on Lilydale line)
target_stops = [
    "Parliament",
    "Flinders Street",
    "Richmond",
    "Camberwell",
    "Box Hill",
    "Blackburn",
    "Ringwood",
    "Croydon",
    "Mooroolbark",
    "Lilydale"
]

# Regex for time format (e.g., 5:02, 13:45)
time_pattern = re.compile(r"\b\d{1,2}:\d{2}\b")

# ---------- EXTRACTION FUNCTION ----------
def extract_train_times(pdf_path, direction):
    rows = []
    current_day = None  # Track Monday–Friday, Saturday, Sunday

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text:
                continue

            lines = text.split('\n')

            for line in lines:
                line = line.strip()

                # Detect and update current day
                if "Monday to Friday" in line:
                    current_day = "Monday to Friday"
                    continue
                elif "Saturday" in line and "Sunday" not in line:
                    current_day = "Saturday"
                    continue
                elif "Sunday" in line:
                    current_day = "Sunday"
                    continue

                # Find first time in the line
                match = time_pattern.search(line)
                if not match:
                    continue

                # Stop name = before first time
                stop_name = line[:match.start()].strip()

                # Check if stop is in target list
                if not any(keyword.lower() in stop_name.lower() for keyword in target_stops):
                    continue

                # Extract all times from the line
                times_str = line[match.start():].strip()
                times = time_pattern.findall(times_str)

                # Assign AM or PM
                for t in times:
                    hour = int(t.split(':')[0])
                    period = "AM" if hour < 12 else "PM"

                    rows.append({
                        "Stop Name": stop_name,
                        "Direction": direction,
                        "Day": current_day if current_day else "Unknown",
                        "Time": t,
                        "Period": period,
                        "Source Document": pdf_path.split("\\")[-1]
                    })

    return pd.DataFrame(rows)

# ---------- RUN EXTRACTION ----------
print("Extracting To Lilydale direction...")
df_lilydale = extract_train_times(pdf_train_lilydale, "To Lilydale")
print(f"Rows from To Lilydale PDF: {len(df_lilydale)}")

print("Extracting To City direction...")
df_city = extract_train_times(pdf_train_city, "To City")
print(f"Rows from To City PDF: {len(df_city)}")

# ---------- COMBINE AND SAVE ----------
final_df = pd.concat([df_lilydale, df_city])
final_df.sort_values(by=["Stop Name", "Day", "Time"], inplace=True)

# Save to CSV
final_df.to_csv(output_csv, index=False, encoding='utf-8-sig')
print(f"Final CSV saved successfully at: {output_csv}")
