SUGGESTIONS = {
    "python": "Complete a beginner Python course, then build 3 small scripts (file handling, API calls, a CLI tool).",
    "java": "Learn core Java and OOP, then build a console project such as a library management system.",
    "javascript": "Practise DOM manipulation and ES6, then build a to-do app and a small API-driven page.",
    "html": "Build 3 static pages from scratch, focusing on semantic tags and forms.",
    "css": "Practise Flexbox and Grid by recreating 2 real websites; learn responsive design.",
    "react": "Learn components, props and hooks, then build a small CRUD app with an API.",
    "django": "Follow the official Django tutorial, then build a blog or portal with login and CRUD.",
    "sql": "Practise joins, grouping and subqueries on sample databases; solve 30 query problems.",
    "mysql": "Install MySQL, design a normalised schema and practise joins and indexes.",
    "mongodb": "Learn documents and collections, then connect MongoDB to a small Node.js or Python app.",
    "git": "Learn commit, branch, merge and pull requests, and push every project to GitHub.",
    "github": "Create a profile, publish your projects with README files and practise pull requests.",
    "docker": "Containerise a small web app with a Dockerfile and run it with Docker Compose.",
    "aws": "Complete a cloud practitioner course and deploy a small app on EC2 or S3.",
    "machine learning": "Take an introductory ML course and complete 2 projects with scikit-learn (classification and regression).",
    "deep learning": "Learn neural-network basics, then build an image classifier with TensorFlow or PyTorch.",
    "data science": "Combine Python, Pandas and visualisation to analyse a public dataset end to end.",
    "data analysis": "Practise cleaning and analysing real datasets with Pandas and Excel; publish one case study.",
    "pandas": "Practise loading, filtering, grouping and merging DataFrames on 3 public datasets.",
    "numpy": "Learn arrays, broadcasting and vectorised operations through small exercises.",
    "power bi": "Build a dashboard from a sales dataset using measures and slicers.",
    "tableau": "Create 3 dashboards from public datasets and publish them to Tableau Public.",
    "excel": "Learn lookup functions, pivot tables and charts; clean a messy dataset.",
    "node.js": "Build a REST API with Express and connect it to a database.",
    "spring boot": "Follow a Spring Boot REST tutorial and build a CRUD service with JPA.",
    "data structures": "Solve 50 problems on arrays, linked lists, stacks, queues, trees and hash maps.",
    "algorithms": "Practise sorting, searching, recursion and dynamic programming on coding platforms.",
    "rest api": "Design and document a small REST API, and test it with Postman.",
    "linux": "Practise common shell commands and permissions on a virtual machine or WSL.",
    "communication": "Practise explaining your projects aloud, join a speaking club and write short technical posts.",
    "teamwork": "Contribute to a group project or open-source issue and document your role.",
    "leadership": "Lead a small team project or student club activity and note the outcome.",
    "problem solving": "Solve one coding or logic problem every day and explain your approach.",
}


def get_suggestion(skill_name):
    return SUGGESTIONS.get(skill_name.lower()) or (
        f"Take a structured beginner course in {skill_name}, build one small project with it, "
        "and add that project to your resume."
    )