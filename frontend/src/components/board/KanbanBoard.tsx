import { useState } from "react";
import {
  DndContext,
  DragOverlay,
  closestCorners,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
  DragStartEvent,
  DragEndEvent,
  DragOverEvent,
} from "@dnd-kit/core";
import { sortableKeyboardCoordinates } from "@dnd-kit/sortable";
import { BoardData, Issue, WorkflowColumn } from "@/types";
import { BoardColumn } from "./BoardColumn";
import { IssueCard } from "./IssueCard";
import { useMoveIssue } from "@/hooks/useBoardState";

interface KanbanBoardProps {
  board: BoardData;
  onIssueClick?: (issue: Issue) => void;
  onAddIssueClick?: (columnId: string) => void;
}

export function KanbanBoard({
  board,
  onIssueClick,
  onAddIssueClick,
}: KanbanBoardProps) {
  const [activeIssue, setActiveIssue] = useState<Issue | null>(null);
  const moveIssueMutation = useMoveIssue(board.project.id);

  // Configure sensors with activation constraint to prevent accidental drags on click
  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: {
        distance: 5,
      },
    }),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates,
    })
  );

  const findColumnByIssueId = (issueId: string): WorkflowColumn | undefined => {
    for (const colData of board.columns) {
      if (colData.issues.some((i) => i.id === issueId)) {
        return colData.column;
      }
    }
    return undefined;
  };

  const handleDragStart = (event: DragStartEvent) => {
    const { active } = event;
    const issue = active.data.current?.issue as Issue;
    if (issue) {
      setActiveIssue(issue);
    }
  };

  const handleDragOver = (_event: DragOverEvent) => {
    // dnd-kit visual feedback
  };

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    setActiveIssue(null);

    if (!over) return;

    const activeIssueId = active.id as string;
    const overId = over.id as string;

    const sourceColumn = findColumnByIssueId(activeIssueId);
    if (!sourceColumn) return;

    // Determine target column and target index
    let targetColumnId = "";
    let targetIndex = 0;

    // Is over a column or another issue?
    const isOverColumn = board.columns.some((c) => c.column.id === overId);
    if (isOverColumn) {
      targetColumnId = overId;
      const targetColData = board.columns.find((c) => c.column.id === targetColumnId);
      targetIndex = targetColData ? targetColData.issues.length : 0;
    } else {
      // Over an issue
      const targetCol = findColumnByIssueId(overId);
      if (!targetCol) return;
      targetColumnId = targetCol.id;
      const targetColData = board.columns.find((c) => c.column.id === targetColumnId);
      if (targetColData) {
        targetIndex = targetColData.issues.findIndex((i) => i.id === overId);
        if (targetIndex === -1) targetIndex = targetColData.issues.length;
      }
    }

    // Calculate fractional position
    const targetColData = board.columns.find((c) => c.column.id === targetColumnId);
    const targetIssues = targetColData ? targetColData.issues.filter((i) => i.id !== activeIssueId) : [];

    let calculatedPosition = 65535.0;

    if (targetIssues.length === 0) {
      calculatedPosition = 65535.0;
    } else if (targetIndex <= 0) {
      // Placed at the top of the column
      const firstPos = targetIssues[0]?.position ?? 65535.0;
      calculatedPosition = firstPos / 2.0;
    } else if (targetIndex >= targetIssues.length) {
      // Placed at the bottom of the column
      const lastPos = targetIssues[targetIssues.length - 1]?.position ?? 65535.0;
      calculatedPosition = lastPos + 65535.0;
    } else {
      // Placed between two cards
      const prevPos = targetIssues[targetIndex - 1]?.position ?? 0;
      const nextPos = targetIssues[targetIndex]?.position ?? 65535.0;
      calculatedPosition = (prevPos + nextPos) / 2.0;
    }

    // Perform optimistic mutation
    moveIssueMutation.mutate({
      issueId: activeIssueId,
      sourceColumnId: sourceColumn.id,
      targetColumnId,
      targetIndex,
      columnId: targetColumnId,
      position: calculatedPosition,
    });
  };

  return (
    <DndContext
      sensors={sensors}
      collisionDetection={closestCorners}
      onDragStart={handleDragStart}
      onDragOver={handleDragOver}
      onDragEnd={handleDragEnd}
    >
      <div className="flex h-[calc(100vh-145px)] w-full gap-4 overflow-x-auto pb-4 pt-1">
        {board.columns.map((colData) => (
          <BoardColumn
            key={colData.column.id}
            column={colData.column}
            issues={colData.issues}
            onIssueClick={onIssueClick}
            onAddIssueClick={onAddIssueClick}
          />
        ))}
      </div>

      <DragOverlay>
        {activeIssue ? <IssueCard issue={activeIssue} isOverlay /> : null}
      </DragOverlay>
    </DndContext>
  );
}
