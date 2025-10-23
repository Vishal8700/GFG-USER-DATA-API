import requests
import json
from bs4 import BeautifulSoup as bs

class scrap:
    def __init__(self, username):
        self.username = username

    def fetchResponse(self):
        BASE_URL = f'https://auth.geeksforgeeks.org/user/{self.username}/practice/'

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

        try:
            profilePage = requests.get(BASE_URL, headers=headers, timeout=10)
        except requests.RequestException:
            return {"error": "Profile Not Found or Network Error"}

        if profilePage.status_code != 200:
            return {"error": "Profile Not Found"}

        soup = bs(profilePage.content, 'html.parser')

        script_tag = soup.find("script", id="__NEXT_DATA__", type="application/json")
        if not script_tag:
            return {"error": "Could not find user data"}

        try:
            user_data = json.loads(script_tag.string)
            user_info = user_data["props"]["pageProps"]["userInfo"]
            user_submissions = user_data["props"]["pageProps"]["userSubmissionsInfo"]
        except (KeyError, json.JSONDecodeError):
            return {"error": "Failed to parse user data"}

        contest_rating = self.getContestRating(soup)

        generalInfo = {
            "userName": self.username,
            "fullName": user_info.get("name", ""),
            "profilePicture": user_info.get("profile_image_url", ""),
            "institute": user_info.get("institute_name", ""),
            "instituteRank": user_info.get("institute_rank", ""),
            "currentStreak": user_info.get("pod_solved_longest_streak", "00"),
            "maxStreak": user_info.get("pod_solved_global_longest_streak", "00"),
            "codingScore": user_info.get("score", 0),
            "monthlyScore": user_info.get("monthly_score", 0),
            "totalProblemsSolved": user_info.get("total_problems_solved", 0),
            "contestRating": contest_rating,
        }

        solvedStats = {}
        for difficulty, problems in user_submissions.items():
            questions = [
                {
                    "question": details["pname"],
                    "questionUrl": f"https://practice.geeksforgeeks.org/problems/{details['slug']}"
                }
                for details in problems.values()
            ]
            solvedStats[difficulty.lower()] = {"count": len(questions), "questions": questions}

        return {
            "info": generalInfo,
            "solvedStats": solvedStats
        }

    def getContestRating(self, soup):
        try:
            score_divs = soup.find_all("div", class_=lambda x: x and "scoreCard_head_left--score" in x)
            for div in score_divs:
                parent = div.find_parent("div", class_=lambda x: x and "scoreCard_head" in x)
                if parent:
                    text_div = parent.find("div", class_=lambda x: x and "scoreCard_head_left--text" in x)
                    if text_div and "Contest Rating" in text_div.get_text():
                        return div.get_text().strip()
            contest_elements = soup.find_all(string=lambda text: text and "Contest Rating" in text)
            if contest_elements:
                for elem in contest_elements:
                    parent = elem.find_parent("div")
                    if parent:
                        rating_div = parent.find_next_sibling("div") or parent.find_parent("div")
                        if rating_div:
                            rating_text = rating_div.get_text().strip()
                            if rating_text.isdigit():
                                return rating_text
            return "N/A"
        except Exception:
            return "N/A"
