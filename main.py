from fastapi import FastAPI, UploadFile, File
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import io

app = FastAPI() #for website

app.add_middleware( #back & frontend communication link
    CORSMiddleware,
    allow_origins=["*"], #allows everything (change later)
    allow_methods=["*"],
    allow_headers=["*"],
)


class CFDD_Backend:
    def __init__(self):
        #self.constraints = { #schema constraints
            #"launchYear": lambda x: len(str(x)) == 4,
            #"propellant": lambda x: len(str(x)) <= 15,
            #"motorID": lambda x: len(str(x)) <= 10
        #mapping raw flight computer headers to schema
        self.header_map = {
            'acceleration': 'Max_Accel',
            'speed': 'Max_Vel',
            'height': 'Apogee',
            'year': 'Launch_YR'
        }
    def process_flight_log(self, df):
        #translates raw telemetry data into analysis-ready data
        df = df.rename(columns=self.header_map) #rename raw to schema name

        report = { #extracting key metrics
            "Launch_YR": int(df['Launch_YR'].iloc[0]) if 'Launch_YR' in df.columns else "N/A",
            "Apogee_ft": round(df['Apogee'].max(), 2) if 'Apogee' in df.columns else 0,
            "Max_Velocity_fps": round(df['Max_Vel'].max(), 2) if 'Max_Vel' in df.columns else 0,
            "Max_G_Force": round(df['Max_Accel'].max() / 9.8, 2) if 'Max_Accel' in df.columns else 0,
            "Total_Data_Points": len(df)
        }

        if report["Launch_YR"] != "N/A" and len(str(report["Launch_YR"])) != 4:
            report["Validation_Error"] = "Launch_YR constraint violated (Must be 4 digits)"

        return report

backend = CFDD_Backend()

@app.post("/upload-and-report/")
async def upload_and_report(file: UploadFile = File(...)):
    contents = await file.read()

    #low_memory=False handles large number of columns in log
    df = pd.read_csv(io.BytesIO(contents), low_memory=False)

    analysis_report = backend.process_flight_log(df)

    return{
        "status": "Success",
        "filename": file.filename,
        "report": analysis_report
    }