from dataclasses import dataclass
from urllib.parse import urljoin, urlparse, parse_qs

import pandas as pd
import requests
from bs4 import BeautifulSoup


BASE_URL = "https://www.scrapethissite.com/pages/forms/"
OUTPUT_FILE = "hockey_team_statistics.csv"


@dataclass
class TeamSeason:
    """Statistics for one hockey team in one season."""

    team_name: str
    year: int
    wins: int
    losses: int
    overtime_losses: int
    win_percentage: float
    goals_for: int
    goals_against: int

    def goal_differential(self):
        """Return goals scored minus goals allowed."""
        return self.goals_for - self.goals_against

    def has_winning_record(self):
        """A winning record means more wins than losses."""
        return self.wins > self.losses

    def to_dict(self):
        """Return fields in a format Pandas can turn into a table."""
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
            "Winning Record": self.has_winning_record(),
        }


def cell_text(row, css_class, column_index):
    """Read a table cell by class, with a column-position fallback."""
    cell = row.select_one(f"td.{css_class}")

    if cell is not None:
        return cell.get_text(strip=True)

    # The fallback helps if the site changes a cell's CSS class.
    cells = row.find_all("td")
    if len(cells) > column_index:
        return cells[column_index].get_text(strip=True)

    return ""


def parse_int(value, default=0):
    """Convert a cell to an integer; blank overtime-loss cells count as zero."""
    value = value.replace(",", "").strip()
    return int(value) if value else default


def get_last_page(soup):
    """Find the highest page number in the pagination links."""
    page_numbers = [1]

    for link in soup.select("ul.pagination a[href], .pagination a[href]"):
        href = link.get("href", "")
        query = parse_qs(urlparse(href).query)
        page_num = query.get("page_num", [])

        if page_num and page_num[0].isdigit():
            page_numbers.append(int(page_num[0]))

    return max(page_numbers)


def parse_team_rows(soup):
    """Turn all team rows on one page into TeamSeason objects."""
    teams = []

    # Each row represents one team in one season.
    for row in soup.select("tr.team"):
        name = cell_text(row, "name", 0)
        year = cell_text(row, "year", 1)

        # Skip rows that are not actual team records.
        if not name or not year:
            continue

        teams.append(
            TeamSeason(
                team_name=name,
                year=parse_int(year),
                wins=parse_int(cell_text(row, "wins", 2)),
                losses=parse_int(cell_text(row, "losses", 3)),
                overtime_losses=parse_int(cell_text(row, "ot-losses", 4)),
                win_percentage=float(cell_text(row, "pct", 5) or 0),
                goals_for=parse_int(cell_text(row, "gf", 6)),
                goals_against=parse_int(cell_text(row, "ga", 7)),
            )
        )

    return teams


def scrape_hockey_teams():
    """Download every results page and return all team-season records."""
    session = requests.Session()
    session.headers.update(
        {"User-Agent": "Mozilla/5.0 (compatible; HockeyStatsClassProject/1.0)"}
    )

    # Load the first page once to discover how many pages are available.
    first_response = session.get(BASE_URL, params={"page_num": 1}, timeout=30)
    first_response.raise_for_status()
    first_soup = BeautifulSoup(first_response.text, "html.parser")
    last_page = get_last_page(first_soup)

    all_teams = parse_team_rows(first_soup)

    # Visit each remaining page in order and add its team records.
    for page_num in range(2, last_page + 1):
        response = session.get(
            BASE_URL, params={"page_num": page_num}, timeout=30
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        all_teams.extend(parse_team_rows(soup))

    return all_teams


def print_summary(teams):
    """Print the assignment's requested summary statistics."""
    if not teams:
        print("No team records were collected.")
        return

    winning_teams = [team for team in teams if team.has_winning_record()]
    most_wins = max(teams, key=lambda team: team.wins)
    highest_percentage = max(teams, key=lambda team: team.win_percentage)
    best_goal_difference = max(teams, key=lambda team: team.goal_differential())

    print(f"Records collected: {len(teams)}")
    print(f"Team-seasons with winning records: {len(winning_teams)}")
    print(
        f"Most wins: {most_wins.team_name} ({most_wins.year}) "
        f"with {most_wins.wins} wins"
    )
    print(
        f"Highest win percentage: {highest_percentage.team_name} "
        f"({highest_percentage.year}) with "
        f"{highest_percentage.win_percentage:.3f}"
    )
    print(
        f"Greatest goal differential: {best_goal_difference.team_name} "
        f"({best_goal_difference.year}) with "
        f"{best_goal_difference.goal_differential():+d}"
    )


def main():
    teams = scrape_hockey_teams()

    # Convert the objects to dictionaries before creating the DataFrame.
    records = [team.to_dict() for team in teams]
    dataframe = pd.DataFrame(records)
    dataframe.to_csv(OUTPUT_FILE, index=False)

    print_summary(teams)
    print(f"\nCSV report saved as: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()