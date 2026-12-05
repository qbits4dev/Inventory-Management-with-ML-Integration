import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function sortProductsAlphabetically<T extends { name: string }>(items: T[]): T[] {
  return [...items].sort((a, b) => a.name.localeCompare(b.name));
}

export const sendWhatsApp = (saleId: string, partyName: string, date: string, total: number, phone?: string) => {
  let p = phone || window.prompt(`Enter WhatsApp number for ${partyName} (e.g. 919876543210):`);
  if (!p) return;
  p = p.replace(/\D/g, '');
  if (p.length === 10) p = '91' + p;
  const message =
    `*Bonagiri Cloth Store*\n\nHello ${partyName},\nYour invoice for *${date}* is ready.\n\n` +
    `*Invoice No:* ${saleId.slice(0, 8).toUpperCase()}\n*Amount:* ₹${total.toLocaleString('en-IN', { minimumFractionDigits: 2 })}\n\nThank you!`;
  window.open(`https://wa.me/${p}?text=${encodeURIComponent(message)}`, '_blank');
};
