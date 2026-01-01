import os
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django_q.tasks import async_task
from .models import BookProject
from .forms import BookProjectForm


# Create your views here.


def upload_book(request):
    if request.method == 'POST':
        form = BookProjectForm(request.POST,request.FILES)

        if form.is_valid():
            book = form.save()
        
            async_task('booktocover.tasks.process_pdf',book.id)

            return redirect('book_detail',book_id= book.id)

    else:
        form = BookProjectForm()

    return render(request,'upload.html',{'form':form})

def book_detail(request,book_id):

    book = get_object_or_404(BookProject,id=book_id)

    images = []
    artistic_images = []

    if book.status == 'Completed':
        images_dir = os.path.join(settings.MEDIA_ROOT,'pages',str(book.id))
        if os.path.exists(images_dir):
            images = sorted([f for f in os.listdir(images_dir) if f.endswith('.png')])

            try:
                images.sort(key = lambda x: int(x.split('_')[1].split('.')[0]))
            except:
                images.sort()
    
    # Get artistic pages if they exist
    if book.page_generation_status == BookProject.PageStatus.COMPLETED:
        artistic_dir = os.path.join(settings.MEDIA_ROOT, 'artistic_pages', str(book.id))
        if os.path.exists(artistic_dir):
            artistic_images = sorted([f for f in os.listdir(artistic_dir) if f.endswith('.png')])
            try:
                artistic_images.sort(key=lambda x: int(x.split('_')[2].split('.')[0]))
            except:
                artistic_images.sort()

    context = {
        'book':book,
        'images':images,
        'artistic_images':artistic_images,
        'MEDIA_URL': settings.MEDIA_URL

    }

    return render(request,'detail.html',context)


def generate_prompt(request, book_id):
    """
    View to trigger the AI cover prompt generation.
    
    Args:
        request: The HTTP request
        book_id: The ID of the book to generate a prompt for
        
    Returns:
        Redirects back to book_detail page
        
    How it works:
    - Gets the book from database
    - Queues the generate_summary_task to run in background
    - Redirects user back to detail page (they'll see status updates)
    """
    book = get_object_or_404(BookProject, id=book_id)
    
    # Only trigger if not already generated or processing
    if book.summary_status == BookProject.SummaryStatus.PENDING:
        # Queue the background task
        async_task('booktocover.tasks.generate_summary_task', book_id)
        
        # Update status immediately so button disappears
        book.summary_status = BookProject.SummaryStatus.PROCESSING
        book.save()
    
    # Redirect back to detail page
    return redirect('book_detail', book_id=book_id)


def generate_cover(request, book_id):
    """
    Phase 4: View to trigger the AI cover image generation.
    
    Args:
        request: The HTTP request
        book_id: The ID of the book to generate a cover for
        
    Returns:
        Redirects back to book_detail page
        
    How it works:
    - Gets the book from database
    - Checks if prompt is ready
    - Queues the generate_cover_task to run in background
    - Redirects user back to detail page
    """
    book = get_object_or_404(BookProject, id=book_id)
    
    # Only trigger if we have a prompt and haven't generated a cover yet
    if (book.generated_prompt and 
        book.cover_status == BookProject.CoverStatus.PENDING):
        # Queue the background task
        async_task('booktocover.tasks.generate_cover_task', book_id)
        
        # Update status immediately so button disappears
        book.cover_status = BookProject.CoverStatus.PROCESSING
        book.save()
    
    # Redirect back to detail page
    return redirect('book_detail', book_id=book_id)


def generate_pages(request, book_id):
    """
    Phase 5: View to trigger artistic page generation.
    
    Args:
        request: The HTTP request
        book_id: The ID of the book to generate pages for
        
    Returns:
        Redirects back to book_detail page
    """
    book = get_object_or_404(BookProject, id=book_id)
    
    # Handle toggle for all pages
    if request.method == 'POST':
        generate_all = request.POST.get('generate_all') == 'on'
        book.generate_all_pages = generate_all
        book.save()
    
    # Only trigger if we have a prompt and haven't generated pages yet
    if (book.generated_prompt and 
        book.page_generation_status == BookProject.PageStatus.PENDING):
        # Queue the background task
        async_task('booktocover.tasks.generate_artistic_pages_task', book_id)
        
        # Update status immediately
        book.page_generation_status = BookProject.PageStatus.PROCESSING
        book.save()
    
    # Redirect back to detail page
    return redirect('book_detail', book_id=book_id)
