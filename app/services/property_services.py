from oracle_adb_handler import OracleADBClient
from config_loader import load_adw_config , ADWConfig

class PropertyService:

    def get_saved_properties(self, user_id: str):
        get_user_saved_properties_query = """
            SELECT
                p.PROPERTY_ID, p.PROPERTY_NAME, p.PROPERTY_TYPE, p.CITY, p.AREA, p.SUB_AREA
            FROM USER_SAVED_PROPERTIES usp
            JOIN PROPERTY_FULL_DETAILS p
                ON TO_CHAR(p.PROPERTY_ID) = usp.PROPERTY_ID
            WHERE TO_CHAR(usp.USER_ID) = :user_id
        """
        params = {"user_id":user_id}

        adb_client = OracleADBClient(load_adw_config())
        ouptut_df = adb_client.execute_query_df(get_user_saved_properties_query ,params)

        if ouptut_df.empty:
            print("ouptut_df is empty")
            final_json = {
                "user_id":user_id,
                "status":1,
                "result_recommendation":[]
            }
            return final_json

        result = [
            {
                str(row["PROPERTY_ID"]): row.drop("PROPERTY_ID").to_dict()
            }
            for _, row in ouptut_df.iterrows()
        ]
        final_json = {
            "user_id":user_id,
            "status":1,
            "result_recommendation":result
        }
        return final_json

    def get_property_details(self, user_id: str, property_id: str):
        # Property enrichment logic here
        return "Simple"
        raise NotImplementedError

    def save_property(self, session_id: str, user_id: str, property_id: str):
        # Save property logic here
        sample_query = """
            INSERT INTO user_saved_properties (user_id, property_id)
            VALUES (:1, :2)
        """
        params = (user_id, property_id)

        adb_client = OracleADBClient(load_adw_config())
        adb_client.execute_single_non_query(sample_query,params)
        
        final_json = {
            "session_id":session_id,
            "user_id":user_id,
            "status":1,
            "result_recommendation":"Insertion succefull"
        }
        return final_json
