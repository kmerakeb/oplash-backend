# research/models.py
"""
Research Management Models - Enterprise LMS
Complete academic research & collaboration platform
"""

from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator, FileExtensionValidator
from django.utils import timezone
from django.urls import reverse
import uuid

User = get_user_model()


# ==================== CORE MODELS ====================

class ResearchArea(models.Model):
    """Research areas/disciplines."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, unique=True)
    slug = models.SlugField(max_length=250, unique=True)
    description = models.TextField(blank=True)
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='sub_areas'
    )
    icon = models.CharField(max_length=100, blank=True)
    color = models.CharField(max_length=7, default='#3B82F6')
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Research Areas"
        ordering = ['order', 'name']
        indexes = [
            models.Index(fields=['parent', 'is_active']),
            models.Index(fields=['slug']),
        ]
    
    def __str__(self):
        return self.name


class ResearchProject(models.Model):
    """Main research project model."""
    
    STATUS_CHOICES = [
        ('planning', 'Planning'),
        ('in_progress', 'In Progress'),
        ('data_collection', 'Data Collection'),
        ('analysis', 'Analysis'),
        ('writing', 'Writing'),
        ('review', 'Under Review'),
        ('completed', 'Completed'),
        ('published', 'Published'),
        ('archived', 'Archived'),
    ]
    
    VISIBILITY_CHOICES = [
        ('public', 'Public'),
        ('institutional', 'Institutional'),
        ('private', 'Private'),
        ('confidential', 'Confidential'),
    ]
    
    # Basic Information
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=500)
    slug = models.SlugField(max_length=550, unique=True)
    abstract = models.TextField(help_text="Research abstract/summary")
    description = models.TextField(help_text="Detailed project description")
    
    # Research Classification
    research_area = models.ForeignKey(
        ResearchArea,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='projects'
    )
    keywords = models.CharField(max_length=500, blank=True, help_text="Comma-separated keywords")
    
    # Project Details
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planning')
    visibility = models.CharField(max_length=20, choices=VISIBILITY_CHOICES, default='private')
    
    # Team
    principal_investigator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='pi_projects'
    )
    co_investigators = models.ManyToManyField(
        User,
        blank=True,
        related_name='co_investigator_projects'
    )
    
    # Funding
    funding_source = models.CharField(max_length=300, blank=True)
    grant_number = models.CharField(max_length=100, blank=True)
    budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )
    
    # Timeline
    start_date = models.DateField()
    expected_end_date = models.DateField()
    actual_end_date = models.DateField(null=True, blank=True)
    
    # IRB/Ethics
    requires_irb = models.BooleanField(default=False, help_text="Requires IRB approval")
    irb_approval_number = models.CharField(max_length=100, blank=True)
    irb_approval_date = models.DateField(null=True, blank=True)
    
    # Media
    thumbnail = models.ImageField(
        upload_to='research/projects/thumbnails/%Y/%m/',
        null=True,
        blank=True
    )
    
    # Metrics
    view_count = models.IntegerField(default=0)
    citation_count = models.IntegerField(default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['research_area', 'status']),
            models.Index(fields=['principal_investigator']),
            models.Index(fields=['slug']),
        ]
    
    def __str__(self):
        return self.title
    
    def get_absolute_url(self):
        return reverse('research_project_detail', kwargs={'slug': self.slug})


class ResearchMilestone(models.Model):
    """Project milestones and deliverables."""
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('delayed', 'Delayed'),
        ('cancelled', 'Cancelled'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        ResearchProject,
        on_delete=models.CASCADE,
        related_name='milestones'
    )
    title = models.CharField(max_length=300)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Timeline
    due_date = models.DateField()
    completed_date = models.DateField(null=True, blank=True)
    
    # Assignment
    assigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    # Progress
    progress_percentage = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['project', 'order', 'due_date']
    
    def __str__(self):
        return f"{self.project.title} - {self.title}"


# ==================== PUBLICATIONS ====================

class Publication(models.Model):
    """Research publications and papers."""
    
    TYPE_CHOICES = [
        ('journal_article', 'Journal Article'),
        ('conference_paper', 'Conference Paper'),
        ('book_chapter', 'Book Chapter'),
        ('book', 'Book'),
        ('thesis', 'Thesis/Dissertation'),
        ('technical_report', 'Technical Report'),
        ('working_paper', 'Working Paper'),
        ('preprint', 'Preprint'),
        ('poster', 'Poster'),
        ('presentation', 'Presentation'),
    ]
    
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('under_review', 'Under Review'),
        ('accepted', 'Accepted'),
        ('published', 'Published'),
        ('rejected', 'Rejected'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        ResearchProject,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='publications'
    )
    
    # Publication Details
    title = models.CharField(max_length=500)
    abstract = models.TextField()
    publication_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    
    # Authors
    authors = models.ManyToManyField(
        User,
        through='AuthorContribution',
        related_name='publications'
    )
    
    # Publication Info
    journal_name = models.CharField(max_length=300, blank=True)
    conference_name = models.CharField(max_length=300, blank=True)
    publisher = models.CharField(max_length=200, blank=True)
    volume = models.CharField(max_length=50, blank=True)
    issue = models.CharField(max_length=50, blank=True)
    pages = models.CharField(max_length=50, blank=True)
    publication_date = models.DateField(null=True, blank=True)
    
    # Identifiers
    doi = models.CharField(max_length=200, blank=True, help_text="Digital Object Identifier")
    isbn = models.CharField(max_length=20, blank=True)
    issn = models.CharField(max_length=20, blank=True)
    arxiv_id = models.CharField(max_length=50, blank=True)
    pmid = models.CharField(max_length=20, blank=True, help_text="PubMed ID")
    
    # Files
    pdf_file = models.FileField(
        upload_to='research/publications/%Y/%m/',
        null=True,
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=['pdf'])]
    )
    supplementary_materials = models.FileField(
        upload_to='research/supplementary/%Y/%m/',
        null=True,
        blank=True
    )
    
    # External Links
    external_url = models.URLField(max_length=500, blank=True)
    preprint_url = models.URLField(max_length=500, blank=True)
    
    # Keywords & Classification
    keywords = models.CharField(max_length=500, blank=True)
    research_area = models.ForeignKey(
        ResearchArea,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='publications'
    )
    
    # Metrics
    citation_count = models.IntegerField(default=0)
    download_count = models.IntegerField(default=0)
    view_count = models.IntegerField(default=0)
    
    # Open Access
    is_open_access = models.BooleanField(default=False)
    license_type = models.CharField(max_length=100, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-publication_date', '-created_at']
        indexes = [
            models.Index(fields=['status', '-publication_date']),
            models.Index(fields=['publication_type']),
            models.Index(fields=['doi']),
        ]
    
    def __str__(self):
        return self.title


class AuthorContribution(models.Model):
    """Author contributions to publications."""
    
    ROLE_CHOICES = [
        ('first', 'First Author'),
        ('corresponding', 'Corresponding Author'),
        ('senior', 'Senior Author'),
        ('equal', 'Equal Contribution'),
        ('contributor', 'Contributor'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    publication = models.ForeignKey(Publication, on_delete=models.CASCADE)
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='contributor')
    author_order = models.IntegerField(default=0)
    affiliation = models.CharField(max_length=300, blank=True)
    contribution_description = models.TextField(blank=True)
    
    class Meta:
        ordering = ['publication', 'author_order']
        unique_together = ['publication', 'author']
    
    def __str__(self):
        return f"{self.author.get_full_name()} - {self.publication.title}"


# ==================== DATA & RESOURCES ====================

class Dataset(models.Model):
    """Research datasets."""
    
    ACCESS_LEVEL_CHOICES = [
        ('public', 'Public'),
        ('registered', 'Registered Users'),
        ('project_members', 'Project Members Only'),
        ('restricted', 'Restricted'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        ResearchProject,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='datasets'
    )
    
    title = models.CharField(max_length=300)
    description = models.TextField()
    version = models.CharField(max_length=20, default='1.0')
    
    # Data Details
    data_type = models.CharField(max_length=100)
    file_format = models.CharField(max_length=50)
    size_bytes = models.BigIntegerField(default=0)
    
    # Files
    dataset_file = models.FileField(
        upload_to='research/datasets/%Y/%m/',
        null=True,
        blank=True
    )
    codebook_file = models.FileField(
        upload_to='research/codebooks/%Y/%m/',
        null=True,
        blank=True
    )
    
    # Access
    access_level = models.CharField(
        max_length=20,
        choices=ACCESS_LEVEL_CHOICES,
        default='project_members'
    )
    license = models.CharField(max_length=200, blank=True)
    doi = models.CharField(max_length=200, blank=True)
    
    # Citation
    citation = models.TextField(blank=True)
    
    # Metrics
    download_count = models.IntegerField(default=0)
    
    # Metadata
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Datasets"
        ordering = ['-created_at']
    
    def __str__(self):
        return self.title


# ==================== COLLABORATION ====================

class ResearchCollaboration(models.Model):
    """Team member roles in research projects."""
    
    ROLE_CHOICES = [
        ('pi', 'Principal Investigator'),
        ('co_pi', 'Co-Principal Investigator'),
        ('researcher', 'Researcher'),
        ('research_assistant', 'Research Assistant'),
        ('data_analyst', 'Data Analyst'),
        ('statistician', 'Statistician'),
        ('consultant', 'Consultant'),
        ('advisor', 'Advisor'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        ResearchProject,
        on_delete=models.CASCADE,
        related_name='collaborations'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='research_collaborations'
    )
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    responsibilities = models.TextField(blank=True)
    
    # Permissions
    can_edit = models.BooleanField(default=False)
    can_manage_team = models.BooleanField(default=False)
    can_publish = models.BooleanField(default=False)
    
    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ['project', 'user']
        ordering = ['project', 'role']
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.project.title} ({self.get_role_display()})"


# ==================== PARTNERS & INSTITUTIONS ====================

class Institution(models.Model):
    """Research institutions and organizations."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=300, unique=True)
    short_name = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    
    # Contact
    website = models.URLField(max_length=500, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    
    # Address
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    
    # Media
    logo = models.ImageField(
        upload_to='research/institutions/',
        null=True,
        blank=True
    )
    
    # Classification
    institution_type = models.CharField(
        max_length=50,
        choices=[
            ('university', 'University'),
            ('research_institute', 'Research Institute'),
            ('government', 'Government Agency'),
            ('ngo', 'NGO'),
            ('private', 'Private Organization'),
            ('other', 'Other'),
        ],
        default='university'
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Partnership(models.Model):
    """Research partnerships."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        ResearchProject,
        on_delete=models.CASCADE,
        related_name='partnerships'
    )
    institution = models.ForeignKey(
        Institution,
        on_delete=models.CASCADE,
        related_name='partnerships'
    )
    
    partnership_type = models.CharField(
        max_length=50,
        choices=[
            ('funding', 'Funding Partner'),
            ('collaborative', 'Collaborative Partner'),
            ('data', 'Data Provider'),
            ('technical', 'Technical Support'),
            ('advisory', 'Advisory'),
        ]
    )
    
    description = models.TextField(blank=True)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['project', 'institution']
        ordering = ['project', 'start_date']
    
    def __str__(self):
        return f"{self.project.title} - {self.institution.name}"


# ==================== ACTIVITY & LOGS ====================

class ResearchActivity(models.Model):
    """Activity log for research projects."""
    
    ACTIVITY_TYPES = [
        ('project_created', 'Project Created'),
        ('milestone_completed', 'Milestone Completed'),
        ('publication_added', 'Publication Added'),
        ('dataset_uploaded', 'Dataset Uploaded'),
        ('team_member_added', 'Team Member Added'),
        ('status_changed', 'Status Changed'),
        ('comment_added', 'Comment Added'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        ResearchProject,
        on_delete=models.CASCADE,
        related_name='activities'
    )
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    activity_type = models.CharField(max_length=30, choices=ACTIVITY_TYPES)
    description = models.TextField()
    metadata = models.JSONField(default=dict)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Research Activities"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['project', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.project.title} - {self.get_activity_type_display()}"


# ==================== ANALYTICS ====================

class ResearchMetrics(models.Model):
    """Aggregate metrics for research projects."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.OneToOneField(
        ResearchProject,
        on_delete=models.CASCADE,
        related_name='metrics'
    )
    
    # Engagement Metrics
    total_views = models.IntegerField(default=0)
    total_downloads = models.IntegerField(default=0)
    total_citations = models.IntegerField(default=0)
    
    # Output Metrics
    publications_count = models.IntegerField(default=0)
    datasets_count = models.IntegerField(default=0)
    presentations_count = models.IntegerField(default=0)
    
    # Team Metrics
    team_size = models.IntegerField(default=0)
    active_collaborators = models.IntegerField(default=0)
    
    # Impact
    h_index = models.IntegerField(default=0)
    impact_factor = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )
    
    last_calculated = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Research Metrics"
    
    def __str__(self):
        return f"Metrics for {self.project.title}"