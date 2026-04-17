from fastapi import APIRouter, HTTPException, Query

from .. import email_store, gmail_client, profiles, projects

router = APIRouter(tags=["emails"])


@router.post("/sync")
def sync(max_results: int = 200, query: str | None = None, recluster: bool = True):
    try:
        state = email_store.load_sync_state()
        existing_ids = set(email_store.load_threads().keys())

        if state.get("historyId") and existing_ids:
            try:
                new_ids = gmail_client.list_history_thread_ids(state["historyId"])
            except Exception:
                new_ids = gmail_client.list_thread_ids(max_results=max_results, query=query)
        else:
            new_ids = gmail_client.list_thread_ids(max_results=max_results, query=query)

        fetched = []
        for tid in new_ids[:max_results]:
            try:
                fetched.append(gmail_client.get_thread(tid))
            except Exception:
                continue

        if fetched:
            email_store.upsert_threads(fetched)

        try:
            new_history_id = gmail_client.get_history_id()
            if new_history_id:
                email_store.save_sync_state({"historyId": new_history_id})
        except Exception:
            pass

        profiles.build_profiles()
        if recluster:
            try:
                projects.regenerate_projects()
            except Exception:
                pass

        return {
            "fetched": len(fetched),
            "totalThreads": len(email_store.load_threads()),
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/threads")
def list_threads(project: str | None = Query(None), profile: str | None = Query(None)):
    proj_data = projects.load_projects()
    return email_store.list_summaries(
        project_filter=project,
        profile_filter=profile,
        project_map=proj_data.get("threadToProject", {}),
    )


@router.get("/threads/{thread_id}")
def get_thread(thread_id: str):
    t = email_store.get_thread(thread_id)
    if not t:
        raise HTTPException(status_code=404, detail="Thread not found. Sync first.")
    return t
