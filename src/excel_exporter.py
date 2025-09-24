import logging
from typing import List
from pathlib import Path
import pandas as pd

from src.models import Exhibitor
from src.config import OUTPUT_DIR, EXCEL_FILENAME

logger = logging.getLogger(__name__)


class ExcelExporter:
    def __init__(self, filename: str = EXCEL_FILENAME):
        self.filename = filename
        self.output_path = OUTPUT_DIR / filename

    def export_to_excel(self, exhibitors: List[Exhibitor]) -> Path:
        """Export exhibitor data to Excel file"""
        try:
            if not exhibitors:
                logger.warning("No exhibitors to export")
                return None

            data = [ex.to_dict() for ex in exhibitors]
            df = pd.DataFrame(data)

            df = df[['Name', 'Logo', 'Stand', 'Heading', 'Address', 'Email', 'Phone', 'Website', 'Description']]

            with pd.ExcelWriter(self.output_path, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Exhibitors', index=False)

                worksheet = writer.sheets['Exhibitors']

                for column_cells in worksheet.columns:
                    length = max(len(str(cell.value)) for cell in column_cells)
                    adjusted_width = min(length + 2, 50)
                    worksheet.column_dimensions[column_cells[0].column_letter].width = adjusted_width

                worksheet.freeze_panes = 'A2'

            logger.info(f"Successfully exported {len(exhibitors)} exhibitors to {self.output_path}")
            return self.output_path

        except Exception as e:
            logger.error(f"Failed to export to Excel: {e}")
            raise

    def export_to_csv(self, exhibitors: List[Exhibitor]) -> Path:
        """Export exhibitor data to CSV file as backup"""
        try:
            csv_path = self.output_path.with_suffix('.csv')
            data = [ex.to_dict() for ex in exhibitors]
            df = pd.DataFrame(data)
            df.to_csv(csv_path, index=False, encoding='utf-8-sig')
            logger.info(f"Backup CSV saved to {csv_path}")
            return csv_path
        except Exception as e:
            logger.error(f"Failed to export to CSV: {e}")
            return None