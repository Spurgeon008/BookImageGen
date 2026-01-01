"""
AI Utilities for BookToCover Project
This module contains all the logic for extracting text from PDFs,
chunking it, summarizing it, and generating cover prompts using Google Gemini.
"""

import os
from pypdf import PdfReader
from google import genai
from django.conf import settings


def extract_text(pdf_path):
    """
    Step 1: Extract all text from a PDF file.
    
    Args:
        pdf_path (str): The full file path to the PDF
        
    Returns:
        str: All text content from the PDF combined into one string
        
    How it works:
    - Uses pypdf's PdfReader to open the PDF
    - Loops through every page
    - Extracts text from each page and concatenates it
    """
    try:
        reader = PdfReader(pdf_path)
        text = ""
        
        # Go through each page and extract text
        for page in reader.pages:
            text += page.extract_text() + "\n"
            
        return text
    except Exception as e:
        print(f"Error extracting text from PDF: {e}")
        raise


def chunk_text(text, max_chars=15000):
    """
    Step 2: Split large text into smaller chunks.
    
    Args:
        text (str): The full text to split
        max_chars (int): Maximum characters per chunk (default 15000)
        
    Returns:
        list[str]: A list of text chunks
        
    Why we need this:
    - Even though Gemini has large context windows, we chunk for better summaries
    - We split by paragraphs to keep context intact
    - Smaller chunks give more focused summaries that we can then combine
    """
    chunks = []
    current_chunk = ""
    
    # Split text into paragraphs (double newline)
    paragraphs = text.split('\n\n')
    
    for paragraph in paragraphs:
        # If adding this paragraph would exceed limit, save current chunk and start new one
        if len(current_chunk) + len(paragraph) > max_chars and current_chunk:
            chunks.append(current_chunk.strip())
            current_chunk = paragraph
        else:
            # Add paragraph to current chunk
            current_chunk += "\n\n" + paragraph
    
    # Don't forget the last chunk
    if current_chunk:
        chunks.append(current_chunk.strip())
    
    return chunks


def summarize_chunk(chunk, client):
    """
    Step 3: Summarize one chunk of text using Gemini.
    
    Args:
        chunk (str): The text chunk to summarize
        client: The initialized Gemini client
        
    Returns:
        str: A concise summary of the chunk
        
    How it works:
    - Sends the chunk to Gemini with specific instructions
    - Asks for key themes, characters, settings, and mood
    - Returns a focused summary useful for cover design
    """
    try:
        prompt = f"""You are a literary analyst. Summarize this book excerpt focusing on themes, characters, setting, and mood. Be concise but capture the essence.

Book excerpt:
{chunk}"""
        
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt
        )
        return response.text
    except Exception as e:
        print(f"Error summarizing chunk: {e}")
        raise


def create_cover_prompt(summaries, client):
    """
    Step 4: Generate the final visual art description for a book cover.
    
    Args:
        summaries (list[str]): List of summaries from all chunks
        client: The initialized Gemini client
        
    Returns:
        str: A detailed visual description for generating a book cover
        
    How it works:
    - Combines all summaries
    - Asks Gemini to create a visual art prompt
    - Focuses on style, lighting, mood, colors, and composition
    - This prompt will later be used with DALL-E or Imagen
    """
    try:
        # Combine all summaries into one text
        combined_summary = "\n\n".join(summaries)
        
        prompt = f"""You are an expert book cover designer. Given summaries of a book, create a detailed visual description for a book cover. Focus on:
- Visual style (realistic, abstract, illustrated, etc.)
- Key symbolic elements
- Color palette and mood
- Lighting and atmosphere
- Composition and perspective

Output only the visual description, ready to use as an image generation prompt.

Book summaries:
{combined_summary}"""
        
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt
        )
        return response.text
    except Exception as e:
        print(f"Error creating cover prompt: {e}")
        raise
        raise


def generate_cover_description(pdf_path, api_key):
    """
    Main orchestrator function: Connects all steps together.
    
    Args:
        pdf_path (str): Path to the PDF file
        api_key (str): Google API key
        
    Returns:
        str: The final cover prompt description
        
    Workflow:
    1. Extract all text from PDF
    2. Chunk the text into manageable pieces
    3. Summarize each chunk
    4. Generate final visual prompt from summaries
    """
    # Configure and initialize Gemini client
    client = genai.Client(api_key=api_key)
    
    # Step 1: Extract text
    print("Extracting text from PDF...")
    text = extract_text(pdf_path)
    
    if not text or len(text.strip()) < 100:
        raise ValueError("PDF appears to be empty or has very little text")
    
    # Step 2: Chunk the text
    print("Chunking text...")
    chunks = chunk_text(text)
    print(f"Created {len(chunks)} chunks")
    
    # Step 3: Summarize each chunk
    print("Summarizing chunks...")
    summaries = []
    for i, chunk in enumerate(chunks):
        print(f"Summarizing chunk {i+1}/{len(chunks)}...")
        summary = summarize_chunk(chunk, client)
        summaries.append(summary)
    
    # Step 4: Create final cover prompt
    print("Generating cover prompt...")
    cover_prompt = create_cover_prompt(summaries, client)
    
    return cover_prompt


def generate_cover_image(first_page_path, prompt, api_key, output_path):
    """
    Phase 4: Generate a book cover image using Gemini's image generation.
    
    Args:
        first_page_path (str): Path to the first page PNG (used as reference)
        prompt (str): The visual description from generate_cover_description
        api_key (str): Google API key
        output_path (str): Where to save the generated cover image
        
    Returns:
        str: Path to the saved cover image
        
    How it works:
    - Uses the first page as a base reference image
    - Applies the AI-generated prompt to create artistic cover
    - Uses gemini-2.0-flash-exp model for image generation
    - Saves the result to the specified path
    """
    try:
        from google import genai
        from PIL import Image
        
        # Configure the Gemini client
        client = genai.Client(api_key=api_key)
        
        # Load the first page image as reference
        print(f"Loading reference image: {first_page_path}")
        reference_image = Image.open(first_page_path)
        
        # Enhanced prompt for better cover generation
        enhanced_prompt = f"""
Create a professional book cover based on this description:

{prompt}

Use the provided image as inspiration for layout and composition.
Create an artistic, visually striking book cover suitable for publication.
Do not include any text or titles - only create the visual artwork.
"""
        
        print("Generating cover image with Gemini...")
        response = client.models.generate_content(
            model="gemini-2.5-flash-image",
            contents=[enhanced_prompt, reference_image],
        )
        
        # Extract and save the generated image
        for part in response.parts:
            if part.inline_data is not None:
                generated_image = part.as_image()
                print(f"Saving cover image to: {output_path}")
                generated_image.save(output_path)
                return output_path
        
        raise ValueError("No image was generated in the response")
        
    except Exception as e:
        print(f"Error generating cover image: {e}")
        raise


def generate_artistic_page(page_path, page_number, book_prompt, api_key, output_path):
    """
    Generate an artistic version of a single page.
    
    Args:
        page_path (str): Path to the original page PNG
        page_number (int): Page number (for context)
        book_prompt (str): The book's visual description
        api_key (str): Google API key
        output_path (str): Where to save the artistic page
        
    Returns:
        str: Path to the saved artistic page
        
    How it works:
    - Takes original page image
    - Applies the book's artistic style from the prompt
    - Creates an enhanced, artistic version
    """
    try:
        from google import genai
        from PIL import Image
        
        client = genai.Client(api_key=api_key)
        original_page = Image.open(page_path)
        
        # Create a page-specific prompt
        page_prompt = f"""
Transform this book page (page {page_number}) into an artistic illustration.

Apply this visual style:
{book_prompt}

Keep the page layout and text readable, but apply artistic filters, colors, and atmosphere.
Make it visually striking while maintaining readability.
"""
        
        print(f"Generating artistic version of page {page_number}...")
        response = client.models.generate_content(
            model="gemini-2.5-flash-image",
            contents=[page_prompt, original_page],
        )
        
        for part in response.parts:
            if part.inline_data is not None:
                artistic_page = part.as_image()
                artistic_page.save(output_path)
                return output_path
        
        raise ValueError(f"No image generated for page {page_number}")
        
    except Exception as e:
        print(f"Error generating artistic page {page_number}: {e}")
        raise