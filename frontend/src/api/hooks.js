import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, errorMessage } from "./client";
import { useToast } from "../components/Toast";

/** GET helper: `useGet(["courses", params], "/courses/", params)` */
export function useGet(key, url, params, options = {}) {
  return useQuery({
    queryKey: Array.isArray(key) ? key : [key, params],
    queryFn: () => api.get(url, { params }).then((r) => r.data),
    enabled: url !== null,
    ...options,
  });
}

/**
 * Mutation helper that invalidates query keys and shows toasts.
 * `request` receives the variables and returns an axios promise.
 */
export function useAction(request, { invalidate = [], success, onSuccess } = {}) {
  const qc = useQueryClient();
  const toast = useToast();
  return useMutation({
    mutationFn: (vars) => request(vars).then((r) => r.data),
    onSuccess: (data, vars) => {
      invalidate.forEach((key) => qc.invalidateQueries({ queryKey: [key] }));
      if (success) toast.show(typeof success === "function" ? success(data, vars) : success);
      onSuccess?.(data, vars);
    },
    onError: (err) => toast.show(errorMessage(err), "error"),
  });
}

export { api };
