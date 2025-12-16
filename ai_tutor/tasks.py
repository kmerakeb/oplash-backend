
# ============================================================
# ai_tutor/tasks.py
# ============================================================
from celery import shared_task
from celery.utils.log import get_task_logger

logger = get_task_logger(__name__)


@shared_task(
    bind=True,
    name='ai_tutor.tasks.process_llm_request',
    max_retries=2
)
def process_llm_request(self, query, user_id, context=None):
    """
    Process LLM request asynchronously.
    """
    try:
        from ai_tutor.llm_service import LLMService
        
        llm_service = LLMService()
        response = llm_service.generate_response(query, context=context)
        
        logger.info(f"Processed LLM request for user {user_id}")
        return {
            'status': 'success',
            'response': response,
            'user_id': str(user_id)
        }
        
    except Exception as exc:
        logger.error(f"Error processing LLM request: {exc}")
        raise self.retry(exc=exc)


@shared_task(name='ai_tutor.tasks.sync_embeddings')
def sync_embeddings():
    """
    Sync embeddings to ChromaDB every 4 hours.
    """
    try:
        from ai_tutor.sync_embeddings import sync_all_embeddings
        
        result = sync_all_embeddings()
        logger.info(f"Synced embeddings: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Error syncing embeddings: {e}")
        return {'status': 'failed', 'error': str(e)}
