export type DemoReply = {
  answer: string;
  status: "needs-verification";
  sources: [];
};

export async function getDemoReply(locale: "en" | "te" = "en"): Promise<DemoReply> {
  return {
    answer: locale === "te"
      ? "ఈ డెమోలో న్యాయ సమాచారాన్ని ఇంకా ధృవీకరించలేము. అధికారిక మూలం లేదా అర్హత కలిగిన నిపుణుడిని సంప్రదించడానికి విషయాలు, ప్రశ్నలను క్రమబద్ధం చేయడంలో సహాయపడుతుంది."
      : "This demo cannot verify legal information yet. It can help you organize the facts and questions to take to an official source or qualified professional.",
    status: "needs-verification",
    sources: [],
  };
}
