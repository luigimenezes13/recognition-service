PLATE_LENGTH = 7


class PlateTextNormalizer:
    # Retorna None (ausencia) e nao "" quando o texto nao forma uma placa: a
    # string vazia viajava como se fosse placa lida e era recusada la no dominio.
    def normalize(self, raw_text: str | None) -> str | None:
        if not raw_text:
            return None

        cleaned = "".join(char for char in raw_text if char.isalnum()).upper()
        if len(cleaned) != PLATE_LENGTH:
            return None

        return cleaned
