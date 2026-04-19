#!/usr/bin/env python3

import argparse
import csv
import os
import sys

import requests
from dotenv import load_dotenv

API_BASE = "https://www.robotevents.com/api/v2/teams"

def load_api_key() -> str:
    load_dotenv()
    key = os.environ.get("ROBOTEVENTS_API_KEY", "").strip()
    if not key:
        sys.exit(
            "Error: ROBOTEVENTS_API_KEY not found in .env file.\n"
            "Copy .env.example to .env and add your API key."
        )
    return key

def parse_team_numbers(team_numbers: list[str]) -> list[str]:
    """Filter out empty strings and normalize team number casing."""
    return [t.strip().upper() for t in team_numbers if t.strip()] 

def fetch_teams(api_key: str, team_numbers: list[str]) -> list[dict]:
    """Query the Robotevents API for all given team numbers, chunking to avoid a server-side dedup bug."""
    BATCH = 5
    all_teams: list[dict] = []
    for i in range(0, len(team_numbers), BATCH):
        chunk = team_numbers[i:i + BATCH]
        params = {"number[]": chunk, "myTeams": "false"}
        headers = {"accept": "application/json", "Authorization": f"Bearer {api_key}"}
        resp = requests.get(API_BASE, params=params, headers=headers, timeout=30)
        resp.raise_for_status()
        all_teams.extend(resp.json().get("data", []))
    return all_teams

def deduplicate_teams(teams: list[dict]) -> list[dict]:
    """Deduplicate by team number, prioritizing program.code V5RC or VURC."""
    PRIORITY = {"V5RC", "VURC"}
    by_number: dict[str, list[dict]] = {}
    for team in teams:
        number = team.get("number", "")
        by_number.setdefault(number, []).append(team)

    result = []
    for number, group in by_number.items():
        if len(group) == 1:
            result.append(group[0])
            continue
        priority_teams = [t for t in group if t.get("program", {}).get("code") in PRIORITY]
        if priority_teams:
            result.append(priority_teams[0])
        else:
            result.append(group[0])
    return result


def extract_csv_rows(teams: list[dict]) -> list[list[str]]:
    """Convert API response to rows matching: number, name, city, state, country, age_group."""
    rows = []
    for team in teams:
        team_loc_data = team.get("location", {})

        number = team.get("number", "")
        name = team.get("team_name", "")
        city = team_loc_data.get("city", "")
        state = team_loc_data.get("state", "")
        country = team_loc_data.get("country", "")
        grade = team.get("grade", "")
        rows.append([number, name, city, state, country, "", "", grade, False, "Division 1"])
    return rows

def parse_teams_input(raw: str) -> list[str]:
    """Parse comma or newline separated team input, returning non-empty normalized strings."""
    return [t.strip() for t in raw.replace('\n', ',').split(',') if t.strip()]


def main():
    parser = argparse.ArgumentParser(description="Scrape FRC team info from Robotevents for scrims.")
    parser.add_argument("--teams", type=str, help="Comma-separated team numbers/names (e.g. '471,2147,SCA')")
    args = parser.parse_args()

    api_key = load_api_key()

    if args.teams:
        teams = parse_teams_input(args.teams)
    else:
        raw = input("Enter team numbers/names (comma or newline separated): ")
        teams = parse_teams_input(raw)

    teams = parse_team_numbers(teams)
    api_teams = fetch_teams(api_key, teams)

    teams = deduplicate_teams(api_teams)

    rows = extract_csv_rows(teams)

    with open("output.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["Number","Name","City","State","Country","Short Name","School","Sponsor","Grade","Checked In","Division"])
        writer.writerows(rows)

    print(f"Saved {len(rows)} team(s) to output.csv")
    
    
    # print(res)


if __name__ == "__main__":
    main()