# pip install supabase python-slugify python-dotenv

import argparse
import json
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from slugify import slugify
from supabase import create_client, Client

def main():
    """
    Ingests quiz questions from a JSON file into Supabase, ensuring the subject exists.
    """
    # 1. Parse command-line arguments
    parser = argparse.ArgumentParser(description="Upload quiz questions to Supabase.")
    parser.add_argument(
        "json_file",
        type=str,
        help='The path to the questions JSON file (e.g., "python_questions.json").',
    )
    parser.add_argument(
        "subject_name",
        type=str,
        help='The human-readable name of the subject (e.g., "Python Basics").',
    )
    args = parser.parse_args()

    json_file_path = Path(args.json_file)
    subject_name = args.subject_name

    # 4. Validation: Check that the JSON file exists
    if not json_file_path.exists():
        print(f"❌ Error: JSON file not found at '{json_file_path}'")
        sys.exit(1)

    # Load environment variables from .env file, overriding any existing ones
    load_dotenv(override=True)

    # 1. Connect: Initialize Supabase client
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

    if not supabase_url or not supabase_key:
        print("❌ Error: SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set in your .env file.")
        sys.exit(1)

    try:
        supabase: Client = create_client(supabase_url, supabase_key)
    except Exception as e:
        print(f"❌ Error connecting to Supabase: {e}")
        sys.exit(1)

    # 2. Idempotency: Check for existing subject or create a new one
    try:
        # Check if a Subject with name == subject_name exists
        existing_subject_response = supabase.table("subjects").select("id").eq("name", subject_name).execute()

        if existing_subject_response.data:
            # If YES: Get its UUID
            subject_id = existing_subject_response.data[0]["id"]
            print(f"📚 Found existing subject '{subject_name}' with ID: {subject_id}")
        else:
            # If NO: Create it and return the new UUID
            print(f"🌱 Creating new subject: '{subject_name}'")
            subject_slug = slugify(subject_name)
            new_subject_response = (
                supabase.table("subjects")
                .insert({"name": subject_name, "slug": subject_slug})
                .execute()
            )
            if new_subject_response.data:
                subject_id = new_subject_response.data[0]["id"]
                print(f"✅ Created new subject '{subject_name}' with ID: {subject_id}")
            else:
                print("❌ Error: Failed to create new subject.")
                sys.exit(1)

    except Exception as e:
        print(f"❌ Error handling subject in Supabase: {e}")
        sys.exit(1)

    # 3. Ingest: Read JSON and upload questions
    try:
        # Read the JSON file
        with open(json_file_path, "r", encoding="utf-8") as f:
            questions = json.load(f)

        if not isinstance(questions, list):
             print(f"❌ Error: JSON file content must be a list of question objects.")
             sys.exit(1)

        # Loop through questions and append the subject_id
        for question in questions:
            question["subject_id"] = subject_id

        # Use bulk insert to upload them
        print(f"Uploading {len(questions)} questions...")
        response = supabase.table("questions").insert(questions).execute()

        # 5. Feedback
        if response.data:
            print(f"\n✅ Successfully uploaded {len(response.data)} questions to subject: '{subject_name}'")
        else:
            print(f"❌ Error during bulk insert: {response.error.message if response.error else 'Unknown error'}")

    except json.JSONDecodeError:
        print(f"❌ Error: Invalid JSON format in '{json_file_path}'.")
        sys.exit(1)
    except Exception as e:
        print(f"❌ An unexpected error occurred during ingestion: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
