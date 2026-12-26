import { Copy } from 'lucide-react';
import { toast } from 'sonner';

import { Button, type ButtonProps } from '@/components/ui/button';

export async function copyText(text: string) {
  try {
    await navigator.clipboard.writeText(text);
    toast('Copied');
    return true;
  } catch {
    toast.error('The browser did not allow copying. Select the text and copy it yourself.');
    return false;
  }
}

export function CopyButton({ text, label = 'Copy', ...props }: ButtonProps & { text: string; label?: string }) {
  return (
    <Button type="button" variant="outline" onClick={() => copyText(text)} {...props}>
      <Copy data-icon="inline-start" />
      {label}
    </Button>
  );
}
