import requests
import pandas as pd
from bs4 import BeautifulSoup


BASE_URL = "https://www.scrapethissite.com/pages/forms/"


class TeamSeason:
    # One object holds the statistics for one team in one season.
    def __init__(self, team_name, year, wins, losses, overtime_losses,
                 win_percentage, goals_for, goals_against):
        self.team_name = team_name
        self.year = year
        self.wins = wins
        self.losses = losses
        self.overtime_losses = overtime_losses
        self.win_percentage = win_percentage
        self.goals_for = goals_for
        self.goals_against = goals_against

    def goal_differential(self):
        return self.goals_for - self.goals_against

    def has_winning_record(self):
        return self.wins > self.losses

    def to_dict(self):
        # Pandas can use a list of dictionaries to make a DataFrame.
        return {
            "Team": self.team_name,
            "Year": self.year,
            "Wins": self.wins,
            "Losses": self.losses,
            "Overtime Losses": self.overtime_losses,
            "Win Percentage": self.win_percentage,
            "Goals For": self.goals_for,
            "Goals Against": self.goals_against,
            "Goal Differential": self.goal_differential(),
            "Winning Record": self.has_winning_record()
        }


def scrape_teams():
    teams = []
    page_number = 1

    # Keep requesting the next page until one has no team rows.
    while True:
        response = requests.get(
            BASE_URL,
            params={"page_num": page_number}
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        rows = soup.select("tr.team")

        if len(rows) == 0:
            break

        # Each table row contains the statistics for one team-season.
        for row in rows:
            cells = row.find_all("td")

            team_name = cells[0].get_text(strip=True)
            year = int(cells[1].get_text(strip=True))
            wins = int(cells[2].get_text(strip=True))
            losses = int(cells[3].get_text(strip=True))

            # Some older seasons have a blank overtime-loss cell.
            overtime_losses_text = cells[4].get_text(strip=True)
            if overtime_losses_text == "":
                overtime_losses = 0
            else:
                overtime_losses = int(overtime_losses_text)

            win_percentage = float(cells[5].get_text(strip=True))
            goals_for = int(cells[6].get_text(strip=True))
            goals_against = int(cells[7].get_text(strip=True))

            team = TeamSeason(
                team_name,
                year,
                wins,
                losses,
                overtime_losses,
                win_percentage,
                goals_for,
                goals_against
            )

            teams.append(team)

        page_number = page_number + 1

    return teams


def print_summary(teams):
    winning_record_count = 0

    # Count team-seasons with more wins than losses.
    for team in teams:
        if team.has_winning_record():
            winning_record_count = winning_record_count + 1

    most_wins = teams[0]
    highest_win_percentage = teams[0]
    greatest_goal_difference = teams[0]

    # Compare each record to find the requested maximum values.
    for team in teams:
        if team.wins > most_wins.wins:
            most_wins = team

        if team.win_percentage > highest_win_percentage.win_percentage:
            highest_win_percentage = team

        if team.goal_differential() > greatest_goal_difference.goal_differential():
            greatest_goal_difference = team

    print("Records collected:", len(teams))
    print("Team-seasons with winning records:", winning_record_count)
    print(
        "Most wins:",
        most_wins.team_name,
        most_wins.year,
        "with",
        most_wins.wins
    )
    print(
        "Highest win percentage:",
        highest_win_percentage.team_name,
        highest_win_percentage.year,
        "with",
        highest_win_percentage.win_percentage
    )
    print(
        "Greatest goal differential:",
        greatest_goal_difference.team_name,
        greatest_goal_difference.year,
        "with",
        greatest_goal_difference.goal_differential()
    )


def main():
    teams = scrape_teams()

    # Convert the objects to dictionaries, then make and save the DataFrame.
    team_dictionaries = []
    for team in teams:
        team_dictionaries.append(team.to_dict())

    dataframe = pd.DataFrame(team_dictionaries)
    dataframe.to_csv("hockey_team_statistics.csv", index=False)

    print_summary(teams)
    print("Saved hockey_team_statistics.csv")


main()