# your_app/scripts/seed_categories.py

from quiz_core.models import Category, SubCategory

def run():
    categories = {
        "Artificial Intelligence": [
            "Machine Learning",
            "Deep Learning",
            "Neural Networks",
            "Natural Language Processing",
            "Computer Vision",
            "AI Ethics"
        ],
        "Data Science": [
            "Statistics",
            "Data Cleaning",
            "Data Visualization",
            "Pandas",
            "Numpy",
            "Scikit-learn"
        ],
        "Programming": [
            "Python",
            "JavaScript",
            "Algorithms",
            "Software Design",
            "Debugging",
            "Version Control (Git)"
        ],
        "Mathematics": [
            "Linear Algebra",
            "Probability",
            "Statistics",
            "Calculus",
            "Discrete Mathematics",
            "Logic Puzzles"
        ],
        "Physics": [
            "Classical Mechanics",
            "Quantum Physics",
            "Electromagnetism",
            "Thermodynamics",
            "Relativity"
        ],
        "Computer Science Fundamentals": [
            "Data Structures",
            "Complexity Theory",
            "Operating Systems",
            "Networking Basics",
            "Computer Architecture"
        ],
        "Robotics & Engineering": [
            "Robotics",
            "Control Systems",
            "Signal Processing",
            "Embedded Systems"
        ],
        "Ethical AI": [
            "Bias in AI",
            "Fairness & Accountability",
            "AI & Society",
            "Explainability",
            "Privacy Concerns"
        ]
    }

    for category_name, subcategory_list in categories.items():
        category, _ = Category.objects.get_or_create(name=category_name)

        for subcat_name in subcategory_list:
            SubCategory.objects.get_or_create(name=subcat_name, category=category)

    print("✅ Science & AI categories and subcategories seeded successfully.")


#python manage.py runscript seed_categories
