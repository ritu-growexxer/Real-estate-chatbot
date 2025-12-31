from oracle_adb_handler import OracleADBClient
from config_loader import load_adw_config , ADWConfig

class RecommendationService:

    def remove_recommendation(self, user_id: str, property_id: str):
        # Remove recommendation logic
        delete_query = """
            DELETE FROM USER_SAVED_PROPERTIES
            WHERE USER_ID = :user_id
            AND PROPERTY_ID = :property_id
        """
        adb_client = OracleADBClient(load_adw_config())
        adb_client.execute_single_non_query(delete_query,{"user_id": user_id,"property_id": property_id})
        return {
            "status": "success",
            "message": f"Property with id {property_id} removed successfully"
        }

    def process_form(self, session_id: str, user_id: str, preferences: dict):
        # Heavy processing + recommendation logic
        adb_client = OracleADBClient(load_adw_config())
        sample_query = """ SELECT * FROM PROPERTY_MASTER WHERE PROPERTY_ID IN ('2001','2002','2003') """
        sample_df = adb_client.execute_query_df(sample_query)
        result = [
            {
                str(row["PROPERTY_ID"]): row.drop("PROPERTY_ID").to_dict()
            }
            for _, row in sample_df.iterrows()
        ]
        final_json = {
            "session_id":session_id,
            "user_id":user_id,
            "status":1,
            "result_recommendation":result
        }
        return final_json

    def refresh_recommendations(self, session_id: str, user_id: str, previous_recommendations: list):
        # Alternate recommendation logic
        adb_client = OracleADBClient(load_adw_config())
        sample_query = """ SELECT * FROM PROPERTY_MASTER WHERE PROPERTY_ID IN ('2004','2005','2006') """
        sample_df = adb_client.execute_query_df(sample_query)
        result = [
            {
                str(row["PROPERTY_ID"]): row.drop("PROPERTY_ID").to_dict()
            }
            for _, row in sample_df.iterrows()
        ]
        final_json = {
            "session_id":session_id,
            "user_id":user_id,
            "status":1,
            "result_recommendation":result
        }
        return final_json
