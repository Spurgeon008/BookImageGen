from django.db import models

# Create your models here.

class BookProject(models.Model):
    STATUS_CHOICE = [
        ('Pending','Pending'),
        ('Processing','Processing'),
        ('Completed','Completed'),
        ('Failed','Failed'),
    ]

    
        
    title = models.CharField(max_length = 200)
    pdf_file = models.FileField(upload_to = 'pdfs/')
    
    status = models.CharField(max_length=20,choices = STATUS_CHOICE,default = 'Pending')
    created_at = models.DateTimeField(auto_now_add=True)
    

    class SummaryStatus(models.TextChoices):    
        PENDING = 'PE', 'Pending'       # Ready to start
        PROCESSING = 'PR', 'Processing' # AI is working
        COMPLETED = 'CO', 'Completed'   # Done!
        FAILED = 'FA', 'Failed'         # Something went wrong
        
        
        
    summary_status = models.CharField(
        max_length=20,
        choices = SummaryStatus.choices,
        default = SummaryStatus.PENDING,
    )
    
    generated_prompt = models.TextField(blank= True,null = True)
    
    # Phase 4: Cover Image Generation
    class CoverStatus(models.TextChoices):
        PENDING = 'PE', 'Pending'       # Ready to start
        PROCESSING = 'PR', 'Processing' # AI is creating the cover
        COMPLETED = 'CO', 'Completed'   # Cover ready!
        FAILED = 'FA', 'Failed'         # Something went wrong
    
    cover_status = models.CharField(
        max_length=20,
        choices = CoverStatus.choices,
        default = CoverStatus.PENDING,
    )
    
    cover_image = models.ImageField(upload_to='covers/', blank=True, null=True)
    
    # Phase 5: Artistic Page Generation
    class PageStatus(models.TextChoices):
        PENDING = 'PE', 'Pending'       # Ready to start
        PROCESSING = 'PR', 'Processing' # AI is working
        COMPLETED = 'CO', 'Completed'   # Done!
        FAILED = 'FA', 'Failed'         # Something went wrong
    
    page_generation_status = models.CharField(
        max_length=20,
        choices = PageStatus.choices,
        default = PageStatus.PENDING,
    )
    
    generate_all_pages = models.BooleanField(default=False)  # Toggle: 10 pages or all
    pages_generated_count = models.IntegerField(default=0)  # Track progress

    
    
    def __str__(self):
        return self.title