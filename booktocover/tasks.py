import os
from django.conf import settings
from pdf2image import convert_from_path
from .models import BookProject
from django_q.tasks import async_task 
from .utils_ai import generate_cover_description, generate_cover_image, generate_artistic_page



def process_pdf(book_id):

    try: 
        book = BookProject.objects.get(id = book_id)
        book.status = 'Processing'
        book.save()

    
        pdf_file = book.pdf_file.path
        output_folder = os.path.join(settings.MEDIA_ROOT,'pages',str(book_id))

        os.makedirs(output_folder,exist_ok = True)
        images = convert_from_path(pdf_file,dpi=200)


        for i,image in enumerate(images):
            image_name = f'page_{i+1}.png'
            image.save(os.path.join(output_folder,image_name),'PNG')


        book.status = 'Completed'
        book.save()

    except Exception as e:
        print(f"Error processing book {book_id}: {e}")
        book.status = 'Failed'
        book.save()


def generate_summary_task(book_id):
    """
    Background task to generate a cover prompt description using AI.
    
    Args:
        book_id (int): The ID of the BookProject to process
        
    How it works:
    1. Gets the book from database
    2. Updates status to 'Processing'
    3. Gets the PDF path
    4. Calls generate_cover_description from utils_ai.py
    5. Saves the result to generated_prompt field
    6. Updates status to 'Completed' or 'Failed'
    
    This runs in the background via Django-Q2 so it doesn't block the user.
    """
    try:
        # Get the book from database
        book = BookProject.objects.get(id=book_id)
        
        # Update status to show we're working on it
        book.summary_status = BookProject.SummaryStatus.PROCESSING
        book.save()
        
        # Get the PDF file path
        pdf_path = book.pdf_file.path
        
        # Get Google API key from settings
        # Make sure you add GOOGLE_API_KEY to your settings.py or environment variables
        api_key = settings.GOOGLE_API_KEY
        
        # Call the main AI function from utils_ai.py
        cover_prompt = generate_cover_description(pdf_path, api_key)
        
        # Save the result to the database
        book.generated_prompt = cover_prompt
        book.summary_status = BookProject.SummaryStatus.COMPLETED
        book.save()
        
        print(f"✅ Successfully generated cover prompt for book {book_id}")
        
    except Exception as e:
        # If anything goes wrong, mark as failed and save the error
        print(f"❌ Error generating summary for book {book_id}: {e}")
        book.summary_status = BookProject.SummaryStatus.FAILED
        book.save()
        raise  # Re-raise to let Django-Q know the task failed


def generate_cover_task(book_id):
    """
    Phase 4: Background task to generate the actual cover image.
    
    Args:
        book_id (int): The ID of the BookProject to process
        
    How it works:
    1. Gets the book from database
    2. Checks if generated_prompt exists
    3. Gets the first page image as reference
    4. Calls generate_cover_image with the prompt
    5. Saves the cover image to media/covers/
    6. Updates cover_status to 'Completed' or 'Failed'
    """
    try:
        # Get the book from database
        book = BookProject.objects.get(id=book_id)
        
        # Make sure we have a prompt to work with
        if not book.generated_prompt:
            raise ValueError("No generated prompt found. Generate the description first!")
        
        # Update status to show we're working on it
        book.cover_status = BookProject.CoverStatus.PROCESSING
        book.save()
        
        # Get the first page image path
        first_page_dir = os.path.join(settings.MEDIA_ROOT, 'pages', str(book_id))
        first_page_path = os.path.join(first_page_dir, 'page_1.png')
        
        if not os.path.exists(first_page_path):
            raise FileNotFoundError(f"First page not found at {first_page_path}")
        
        # Create covers directory if it doesn't exist
        covers_dir = os.path.join(settings.MEDIA_ROOT, 'covers')
        os.makedirs(covers_dir, exist_ok=True)
        
        # Set output path for the cover
        cover_filename = f'cover_{book_id}.png'
        cover_path = os.path.join(covers_dir, cover_filename)
        
        # Get Google API key
        api_key = settings.GOOGLE_API_KEY
        
        # Generate the cover image
        print(f"🎨 Generating cover for book {book_id}...")
        generate_cover_image(
            first_page_path=first_page_path,
            prompt=book.generated_prompt,
            api_key=api_key,
            output_path=cover_path
        )
        
        # Save the cover image path to database
        book.cover_image = f'covers/{cover_filename}'
        book.cover_status = BookProject.CoverStatus.COMPLETED
        book.save()
        
        print(f"✅ Successfully generated cover for book {book_id}")
        
    except Exception as e:
        # If anything goes wrong, mark as failed
        print(f"❌ Error generating cover for book {book_id}: {e}")
        book.cover_status = BookProject.CoverStatus.FAILED
        book.save()
        raise  # Re-raise to let Django-Q know the task failed


def generate_artistic_pages_task(book_id):
    """
    Phase 5: Generate artistic versions of book pages.
    
    Args:
        book_id (int): The ID of the BookProject to process
        
    How it works:
    1. Gets the book from database
    2. Determines how many pages to process (10 or all)
    3. Processes each page with AI to create artistic version
    4. Saves artistic pages to media/artistic_pages/{book_id}/
    5. Updates progress and status
    """
    try:
        book = BookProject.objects.get(id=book_id)
        
        # Make sure we have a prompt to work with
        if not book.generated_prompt:
            raise ValueError("No generated prompt found. Generate the description first!")
        
        # Update status
        book.page_generation_status = BookProject.PageStatus.PROCESSING
        book.pages_generated_count = 0
        book.save()
        
        # Get original pages directory
        pages_dir = os.path.join(settings.MEDIA_ROOT, 'pages', str(book_id))
        
        # Create artistic pages directory
        artistic_dir = os.path.join(settings.MEDIA_ROOT, 'artistic_pages', str(book_id))
        os.makedirs(artistic_dir, exist_ok=True)
        
        # Get all page files
        page_files = sorted([f for f in os.listdir(pages_dir) if f.endswith('.png')])
        
        try:
            page_files.sort(key=lambda x: int(x.split('_')[1].split('.')[0]))
        except:
            page_files.sort()
        
        # Determine how many pages to process
        max_pages = len(page_files) if book.generate_all_pages else min(10, len(page_files))
        pages_to_process = page_files[:max_pages]
        
        print(f"🎨 Processing {len(pages_to_process)} pages for book {book_id}...")
        
        # Get API key
        api_key = settings.GOOGLE_API_KEY
        
        # Process each page
        for i, page_file in enumerate(pages_to_process, 1):
            page_path = os.path.join(pages_dir, page_file)
            output_path = os.path.join(artistic_dir, f'artistic_{page_file}')
            
            # Generate artistic version
            generate_artistic_page(
                page_path=page_path,
                page_number=i,
                book_prompt=book.generated_prompt,
                api_key=api_key,
                output_path=output_path
            )
            
            # Update progress
            book.pages_generated_count = i
            book.save()
            
            print(f"✅ Completed page {i}/{len(pages_to_process)}")
        
        # Mark as completed
        book.page_generation_status = BookProject.PageStatus.COMPLETED
        book.save()
        
        print(f"✅ Successfully generated {max_pages} artistic pages for book {book_id}")
        
    except Exception as e:
        print(f"❌ Error generating artistic pages for book {book_id}: {e}")
        book.page_generation_status = BookProject.PageStatus.FAILED
        book.save()
        raise