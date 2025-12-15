#!/usr/bin/env python3

# Script to parse vaccination schedule data from ECDC html

import pandas as pd # DataFrame library
from time import sleep 
import requests # HTTP requests
from bs4 import BeautifulSoup # HTML parsing
import os
import matplotlib.pyplot as plt

# Clean the dataframe parsed from raw html table
# Keep rows starting from index 2, and add the combined row at the top
def clean_dataframe(df):
    df = df.dropna(axis=1, how='all')
    df = df.dropna(axis=0, how='all')
    combined_row = df.iloc[0].astype(str) + '_' + df.iloc[1].astype(str)
    result = pd.concat([
        pd.DataFrame([combined_row]),
        df.iloc[2:]
    ], ignore_index=True)
    # set first column of first row to "Country"
    result.iat[0,0] = "Country"
    # replace column names with first row
    result.columns = result.iloc[0]
    # drop first row
    result = result.drop(result.index[0]).reset_index(drop=True)
    # if column name contains 'nan_nan', drop that column
    result = result.loc[:, ~result.columns.str.contains('nan_nan')]
    return result

# function to count non-null entries in each time column, return percentage of countries vaccinating in that time period
def count_non_null_entries(df, disease_name):
    # get country count, which is sum of non-null string entries in 'Country' column
    country_count = df['Country'].apply(lambda x: isinstance(x, str) and x.strip() != '').sum()
    # count non-null string entries in each column, return as dataframe
    counts = {}
    for col in df.columns[1:]:
        counts[col] = df[col].apply(lambda x: isinstance(x, str) and x.strip() != '').sum() # / country_count
    ndf = pd.DataFrame.from_dict(counts, orient='index', columns=[disease_name])
    # transpose the dataframe
    ndf = ndf.transpose()
    return ndf

# function to count non-null entries in each time column
def get_percentage_non_null_entries(df, disease_name):
    #return df.notnull().sum()
    # get country count, which is sum of non-null string entries in 'Country' column
    country_count = df['Country'].apply(lambda x: isinstance(x, str) and x.strip() != '').sum()
    # drop rows where columns [1:] are all null
    df = df.dropna(axis=0, how='all', subset=df.columns[1:])
    df_len = len(df)

    # count non-null string entries in each column, return as dataframe
    counts = {}
    for col in df.columns[1:]:
        counts[col] = df[col].apply(lambda x: isinstance(x, str) and x.strip() != '').sum() / len(df)
    ndf = pd.DataFrame.from_dict(counts, orient='index', columns=[disease_name])
    # transpose the dataframe
    ndf = ndf.transpose()
    return ndf


needed_dirs = ['ecdc_data', 'vaccination_schedules', 'vaccine_count_data','vaccination_plots']
for d in needed_dirs:
    if not os.path.exists(d):
        os.makedirs(d)


diseases = {
    1: "Diphtheria",
    2: "Tetanus",
    3: "Pertussis",
    4: "Poliomyelitis",
    5: "Haemophilus Influenzae Type B Infection",
    6: "Hepatitis B",
    8: "Measles",  
    9: "Mumps",
    10: "Rubella",
    11: "Varicella",
    14: "Tuberculosis",
    15: "Influenza"
}



disease_numbers = diseases.keys()


for i in disease_numbers:
    existing_files = [f for f in os.listdir('./vaccination_schedules') if f.startswith(f'disease_{diseases[i]}') and f.endswith('.csv')]

    if existing_files:
        print(f"Files for DiseaseId={i} already exist: {existing_files}. Skipping.")
    else:
        url = f"https://vaccine-schedule.ecdc.europa.eu/Scheduler/ByDisease?SelectedDiseaseId={i}"
        response = requests.get(url)
        html_content = response.text
        tables = pd.read_html(html_content) # parse html with pandas to get tables (will emit deprecation warning)
        
        soup = BeautifulSoup(html_content, 'html.parser') # Get disease name
        disease_info_divs = soup.find_all('div', class_='col-sm-12')
        disease_info_texts = [div.get_text(strip=True) for div in disease_info_divs]
        disease_name = disease_info_texts[1]
        # split disease_name : and retain first part
        disease_name = disease_name.split(':')[0]
        disease_name_clean = disease_name.replace(' ','_')
        
        # write table to csv file
        filename = ""
        for tindex, table in enumerate(tables):
            filename = f"ecdc_data/disease_{i}_table_{tindex}_{disease_name_clean}_precleaned.csv"
            table.to_csv(filename, index=False)

        # Handle dataframe cleaning:
        disease_df = pd.read_csv(filename)
        cleaned_df = clean_dataframe(disease_df)
        cleaned_filename = f"vaccination_schedules/disease_{disease_name_clean}.csv"
        cleaned_df.to_csv(cleaned_filename, index=False)

        # Get non-null counts
        counts_df = count_non_null_entries(cleaned_df, disease_name)
        counts_filename = f"vaccine_count_data/disease_{disease_name_clean}_counts.csv"
        counts_df.to_csv(counts_filename, index=False)
        print(f"Handled {diseases[i]}: cleaned data saved to {cleaned_filename}, counts saved to {counts_filename}.")
        sleep(1)

    # Create Vaccination Percentage plots
    
    for disease in diseases.values():
        vdf = pd.read_csv(f"vaccination_schedules/disease_{disease.replace(' ','_')}.csv")
        count_df = get_percentage_non_null_entries(vdf, disease)
        

# Create simple bar plots for each disease showing percentage of countries vaccinating at each age
for disease in diseases.values():
    vdf = pd.read_csv(f"vaccination_schedules/disease_{disease.replace(' ','_')}.csv")
    vdf_len = len(vdf)
    count_df = get_percentage_non_null_entries  (vdf, disease)
    # plot the count_df as a bar chart and save to png file
    pplot = count_df.T.plot.bar(title=f"Percentage of Countries Vaccinating for {disease} at Given Age")
    plt.ylabel("Percentage of Countries Vaccinating")
    plt.xlabel("Age Group")
    plt.ylim(0,1)
    plt.tight_layout()
    plt_filename = f"vaccination_plots/disease_{disease.replace(' ','_')}_vaccination_percentage.png"
    plt.savefig(plt_filename)
    plt.close()
    print(f"Saved plot for {disease} to {plt_filename}")