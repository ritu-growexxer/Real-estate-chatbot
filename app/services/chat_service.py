from oracle_adb_handler import OracleADBClient
from config_loader import load_adw_config , ADWConfig

class ChatService:

    def handle_inquiry(self, session_id: str, user_id: str, user_message: str):
        print(user_message)
        if user_message == "TEST":
            return {
            "session_id":session_id,
            "user_id":user_id,
            "llm_response":user_message,
            "status":1
        }

        # LLM + context + recommendation logic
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
            "llm_response":user_message,
            "status":1,
            "result_recommendation":result
        }
        return final_json

        raise NotImplementedError
