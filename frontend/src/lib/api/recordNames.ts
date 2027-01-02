import { useQuery } from "@tanstack/react-query";
import { fetchAllPages } from "./client";
import { Product, Supplier } from "./types";

/** Supplier and product names by ID, for records that store only the ID. */
export function useRecordNames(): Record<string, string> {
  const { data } = useQuery<Record<string, string>>({
    queryKey: ["recordNames"],
    queryFn: async () => {
      const [suppliers, products] = await Promise.all([
        fetchAllPages<Supplier>("/api/v1/suppliers/"),
        fetchAllPages<Product>("/api/v1/products/"),
      ]);
      return Object.fromEntries([
        ...suppliers.map((s) => [s.id, s.legal_name]),
        ...products.map((p) => [p.id, p.product_name]),
      ]);
    },
    staleTime: 30 * 1000,
    retry: false,
  });
  return data ?? NO_NAMES;
}

const NO_NAMES: Record<string, string> = {};
