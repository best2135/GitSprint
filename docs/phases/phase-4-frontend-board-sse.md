# Phase 4: Modern Shadcn/React Kanban Board & Real-Time SSE

## 1. Objectives
- Scaffold the frontend application using React, Vite, TypeScript, Tailwind CSS, and shadcn/ui.
- Build a fluid, accessible Kanban board with drag-and-drop using `@dnd-kit`.
- Implement optimistic UI updates using `@tanstack/react-query` for lag-free card repositioning.
- Implement real-time live synchronization using Server-Sent Events (SSE) streaming from FastAPI via Redis Pub/Sub.
- Build interactive Sprint management views with burndown and velocity charts using `recharts`.

---

## 2. Frontend Structure (`frontend/src/`)

```
frontend/src/
├── components/
│   ├── ui/                   # shadcn primitives (Button, Dialog, Badge, Input, Card, DropdownMenu)
│   ├── board/
│   │   ├── KanbanBoard.tsx   # Main DndContext and column layout container
│   │   ├── BoardColumn.tsx   # SortableContext column container
│   │   ├── IssueCard.tsx     # Draggable card item with priority/assignee badges
│   │   └── IssueDetailModal.tsx # Full issue detail, subtask checklist & GitHub link
│   ├── sprints/
│   │   ├── SprintHeader.tsx  # Active sprint controls (Start, Complete, Story Points sum)
│   │   └── BurndownChart.tsx # Recharts visualization of remaining vs. ideal points
│   └── common/
│       ├── Sidebar.tsx       # Navigation, project selector, theme toggle
│       └── Header.tsx        # User profile, GitHub sync indicator
├── hooks/
│   ├── useBoardState.ts      # Query & optimistic mutation logic for board cards
│   └── useSSE.ts             # EventSource connection for project updates
├── lib/
│   ├── api.ts                # Axios/fetch client with JWT interceptors
│   └── utils.ts              # cn() Tailwind merger
└── types/
    └── index.ts              # Board, Column, Issue, Sprint, and User models
```

---

## 3. Real-Time Server-Sent Events (SSE) Pipeline

### 3.1 Backend SSE Broadcaster (`backend/app/api/routes/sse.py`)
FastAPI uses `sse-starlette` backed by Redis Pub/Sub to broadcast updates across all connected browser clients for a given project:

```python
import asyncio
from fastapi import APIRouter, Request, Query
from sse_starlette.sse import EventSourceResponse
from app.core.redis import get_redis_client

router = APIRouter()

@router.get("/subscribe")
async def subscribe_project_events(request: Request, project_id: str = Query(...)):
    redis = await get_redis_client()
    pubsub = redis.pubsub()
    channel_name = f"gitsprint:events:{project_id}"
    await pubsub.subscribe(channel_name)

    async def event_generator():
        try:
            while True:
                if await request.is_disconnected():
                    break
                message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if message and message["data"]:
                    yield {
                        "event": "board_update",
                        "data": message["data"].decode("utf-8")
                    }
                await asyncio.sleep(0.1)
        finally:
            await pubsub.unsubscribe(channel_name)
            await pubsub.close()

    return EventSourceResponse(event_generator())
```

### 3.2 Frontend SSE Hook (`frontend/src/hooks/useSSE.ts`)
```typescript
import { useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";

export function useProjectSSE(projectId: string | undefined) {
  const queryClient = useQueryClient();

  useEffect(() => {
    if (!projectId) return;

    const eventSource = new EventSource(`/api/v1/sse/subscribe?project_id=${projectId}`);

    eventSource.addEventListener("board_update", (event) => {
      const data = JSON.parse(event.data);
      // Automatically refresh board state when webhook or teammate updates a card
      queryClient.invalidateQueries({ queryKey: ["board", projectId] });
    });

    return () => {
      eventSource.close();
    };
  }, [projectId, queryClient]);
}
```

---

## 4. Drag & Drop with `@dnd-kit` & Optimistic UI

### 4.1 Fractional Indexing for Positioning
Cards are ordered using floating point `position` values (e.g. `65535.0`). Moving an issue between two items calculates:
$$\text{new\_position} = \frac{\text{prev\_pos} + \text{next\_pos}}{2}$$
This eliminates the need to update indices across all sibling cards in the database.

### 4.2 Optimistic Board Mutation Hook (`useBoardState.ts`)
```typescript
export function useMoveIssue(projectId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ issueId, columnId, position }: { issueId: string; columnId: string; position: number }) =>
      api.patch(`/api/v1/issues/${issueId}/move`, { column_id: columnId, position }),
    
    // Instant optimistic update in React state
    onMutate: async ({ issueId, columnId, position }) => {
      await queryClient.cancelQueries({ queryKey: ["board", projectId] });
      const previousBoard = queryClient.getQueryData(["board", projectId]);

      queryClient.setQueryData(["board", projectId], (old: any) => {
        // Relocate issue to new column and update position immediately
        return moveIssueLocally(old, issueId, columnId, position);
      });

      return { previousBoard };
    },
    onError: (err, variables, context) => {
      if (context?.previousBoard) {
        queryClient.setQueryData(["board", projectId], context.previousBoard);
      }
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ["board", projectId] });
    },
  });
}
```

---

## 5. Sprint Burndown Visualization (`BurndownChart.tsx`)
Rendered with `recharts`:
- **X-Axis**: Sprint Timeline (Day 1 through Day 14).
- **Y-Axis**: Story Points.
- **Line 1 (Dashed)**: Ideal Burn Rate ($y = \text{Total Points} - m \cdot t$).
- **Line 2 (Solid)**: Actual Remaining Points recorded by Celery Beat snapshots.

---

## 6. Phase 4 Verification Checklist
- [ ] Dragging an issue card updates local UI instantaneously without layout jitter.
- [ ] Dropping a card persists changes to the backend database via PATCH request.
- [ ] Network failure triggers clean rollback to the original card column.
- [ ] Opening two browser windows side-by-side demonstrates real-time SSE synchronization: moving a card in window 1 moves it in window 2 within <500ms.
- [ ] Burndown chart renders ideal vs. actual remaining story points accurately.
