"use client";

import { motion } from "framer-motion";
import { Card, PageTitle } from "@/components/ui";

export default function Soon({ title, phase, note }: { title: string; phase: number; note: string }) {
  return (
    <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.2 }}>
      <PageTitle title={title} />
      <Card>
        <p className="font-medium">Planned for Phase {phase}</p>
        <p className="mt-1 text-sm text-muted">{note}</p>
      </Card>
    </motion.div>
  );
}
