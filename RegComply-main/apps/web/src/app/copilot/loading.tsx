import { Skeleton } from "@/components/ui/skeleton";

export default function CopilotLoading() {
  return (
    <div className="flex h-[calc(100vh-7rem)] -m-4 sm:-m-6">
      <div className="w-72 border-r border-slate-800 p-3 space-y-3">
        <Skeleton className="h-10 rounded-lg" />
        <Skeleton className="h-8 rounded-md" />
        <div className="space-y-2 mt-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-14 rounded-lg" />
          ))}
        </div>
      </div>
      <div className="flex-1 flex items-center justify-center">
        <div className="text-center">
          <Skeleton className="h-16 w-16 rounded-2xl mx-auto mb-4" />
          <Skeleton className="h-6 w-48 mx-auto mb-2" />
          <Skeleton className="h-4 w-72 mx-auto" />
        </div>
      </div>
    </div>
  );
}
