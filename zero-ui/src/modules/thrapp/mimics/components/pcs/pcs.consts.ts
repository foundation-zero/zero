import { PcsMode } from "@/modules/thrapp/types/thrs";

export const PCS_MODE_KEYS: Record<PcsMode, string> = {
  [PcsMode.Off]: "off",
  [PcsMode.Sailing]: "sailing",
  [PcsMode.Propulsion]: "propulsion",
  [PcsMode.Maneuvering]: "maneuvering",
  [PcsMode.Regeneration]: "regeneration",
};

export const PCS_MODES: PcsMode[] = [
  PcsMode.Off,
  PcsMode.Sailing,
  PcsMode.Propulsion,
  PcsMode.Maneuvering,
  PcsMode.Regeneration,
];
