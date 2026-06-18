from openai import OpenAI
from dotenv import load_dotenv
import os

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def categorize_transaction(merchant_name, description=""):
    prompt = f"""
    Categorize this transaction into one category:

    Fuel
    Meals
    Phone and Internet
    Supplies
    Advertising
    Software and Subscriptions
    Insurance
    Parking and Tolls
    Office Expense
    Professional Services
    Education and Training
    Uncategorized

    Merchant: {merchant_name}
    Description: {description}

    Return only the category name.
    """

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content.strip()