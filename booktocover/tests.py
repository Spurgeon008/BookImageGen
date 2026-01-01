from django.test import TestCase

# Create your tests here.
from .models import BookProject
from . import utils_ai

def generate_summary_task(book_id):

    try :
        book = BookProject.obejcts.get(id = book_id)

    except BookProject.DoesNotExist:
        return "Book not found"

    book.summary_status = BookProject.SummaryStatus.PROCESSING
    book.save()


    try:

        pdf_path = book.pdf_file.path 
        raw_text= utils_ai.extrace_text(pdf_path)

        text_chunks = utils_ai.chunk_text(raw_text)

        chunk_summary = []

        for chunk in text_chunks:

            summary  = utils_ai.summarize_chunk(chunk)
            chunk_summary.append(summary)

        final_prompt = utils_ai.create_cover_prompt(chunk_summary)


        book.generated_prompt = final_prompt
        book.summary_status = BookProject.SummaryStatus.COMPLETED
        book.save()



    except Exception as e : 
        print(f"Error processing book {book_id} : {e}")
        book.summary_status = BookProject.SummaryStatus.FAILED
        book.save()
        