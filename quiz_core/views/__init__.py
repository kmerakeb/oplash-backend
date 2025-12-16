# quiz_core/views/__init__.py
"""
Quiz Core Views Package
========================
Enterprise-level views for question management, analytics, and collaboration.
"""

# Question Management Views
from .question import (
    question_list,
    question_detail,
    question_create,
    question_edit,
    question_duplicate,
    question_delete,
    question_preview,
    question_feedback,
    question_quick_stats,
    calculate_analytics_ajax,
)

# Analytics & Reporting Views
from .analytics import (
    analytics_dashboard,
    question_analytics_detail,
    category_analytics,
    performance_trends,
    quality_report,
    difficulty_report,
    feedback_report,
    analytics_data_json,
    export_analytics_csv,
    recalculate_all_analytics,
)

# Review & Collaboration Views
from .review import (
    review_dashboard,
    review_question,
    review_list,
    comment_add,
    comment_resolve,
    comment_vote,
    feedback_dashboard,
    feedback_resolve,
    comment_list,
    review_stats_json,
)

# Pool Management & Import/Export Views
from .pool import (
    pool_list,
    pool_detail,
    pool_create,
    pool_edit,
    pool_add_questions,
    pool_remove_question,
    pool_reorder,
    pool_delete,
    import_questions,
    import_status,
    export_questions,
    select_questions_for_export,
)

__all__ = [
    # Question Management (12 views)
    'question_list',
    'question_detail',
    'question_create',
    'question_edit',
    'question_duplicate',
    'question_delete',
    'question_preview',
    'question_feedback',
    'question_quick_stats',
    'calculate_analytics_ajax',
    
    # Analytics & Reporting (10 views)
    'analytics_dashboard',
    'question_analytics_detail',
    'category_analytics',
    'performance_trends',
    'quality_report',
    'difficulty_report',
    'feedback_report',
    'analytics_data_json',
    'export_analytics_csv',
    'recalculate_all_analytics',
    
    # Review & Collaboration (10 views)
    'review_dashboard',
    'review_question',
    'review_list',
    'comment_add',
    'comment_resolve',
    'comment_vote',
    'feedback_dashboard',
    'feedback_resolve',
    'comment_list',
    'review_stats_json',
    
    # Pool Management & Import/Export (12 views)
    'pool_list',
    'pool_detail',
    'pool_create',
    'pool_edit',
    'pool_add_questions',
    'pool_remove_question',
    'pool_reorder',
    'pool_delete',
    'import_questions',
    'import_status',
    'export_questions',
    'select_questions_for_export',
]

# Total: 44 enterprise views!
