import json,sys
def build(aid,alias,raum,lights,sensor,lux,luxh,echo,notify,frage_min):
    motion_on={"trigger":"state","entity_id":sensor,"to":"on"}
    alle_aus={"condition":"template","value_template":"{{ lights | select('is_state','on') | list | count == 0 }}"}
    log=lambda m:{"action":"logbook.log","data":{"name":alias,"message":m,"entity_id":lights[0]},"continue_on_error":True}
    return {
     "id":aid,"alias":alias,
     "description":(f"Licht an bei Belegung (nur unter Lux-Schwelle {luxh} oder wenn Licht schon an). "
       f"Nach {frage_min} min ohne Bewegung fragt Alexa im Raum, ob noch jemand da ist (nachts 23–7 Uhr ohne Ansage). "
       "Antwort innerhalb von 2 min: Bewegung, 'Alexa, ich bin noch da' (Alexa-Routine -> Szene/Skript 'Ich bin noch da') "
       "oder ein anderer Sprachbefehl am Echo im Raum. Sonst Licht aus. Bewegung bis 2 min nach dem Ausschalten schaltet ohne Lux-Prüfung wieder ein. "
       "Wurde das Licht von Hand ausgeschaltet, gibt es keine Rückfrage."),
     "triggers":[{"trigger":"state","entity_id":sensor,"from":"off","to":"on"}],
     "conditions":[{"condition":"or","conditions":[
        {"condition":"numeric_state","entity_id":lux,"below":luxh},
        {"condition":"state","entity_id":lights,"state":"on","match":"any"}]}],
     "actions":[
      {"variables":{"lights":lights,"sensor":sensor,"echo":echo,"raum":raum}},
      {"action":"light.turn_on","target":{"entity_id":lights}},
      {"repeat":{"while":[{"condition":"template","value_template":"{{ true }}"}],"sequence":[
        {"wait_template":"{{ not is_state(sensor,'on') }}"},
        {"wait_for_trigger":[motion_on],"timeout":{"minutes":frage_min},"continue_on_timeout":True},
        {"if":[{"condition":"template","value_template":"{{ wait.trigger is none }}"}],"then":[
          {"if":[alle_aus],"then":[log("Licht wurde von Hand ausgeschaltet – keine Rückfrage"),{"stop":"Licht von Hand aus"}]},
          {"variables":{"ts0":"{{ state_attr(echo,'last_called_timestamp') }}","antwort":"","t0":"{{ now().timestamp() }}"}},
          {"if":[{"condition":"time","after":"07:00:00","before":"23:00:00"}],
           "then":[{"action":notify,"data":{"message":f"Ist noch jemand {raum}? Sonst geht das Licht in zwei Minuten aus. Beweg dich kurz oder sag: Alexa, ich bin noch da.","data":{"type":"announce"}},"continue_on_error":True},
                   log("Rückfrage per Alexa gestellt")],
           "else":[log("Nachtmodus: stille Rückfrage (nur Bewegung/Sprachbefehl zählt)")]},
          {"repeat":{"sequence":[
              {"action":"alexa_media.update_last_called","continue_on_error":True},
              {"wait_for_trigger":[
                  dict(motion_on,id="Bewegung"),
                  {"trigger":"event","event_type":"anwesenheit_bestaetigt","id":"Alexa 'Ich bin noch da'"},
                  {"trigger":"state","entity_id":echo,"attribute":"last_called_timestamp","id":"Sprachbefehl am Echo"}],
               "timeout":{"seconds":15},"continue_on_timeout":True},
              {"if":[{"condition":"template","value_template":"{{ wait.trigger is not none }}"}],
               "then":[{"variables":{"antwort":"{{ wait.trigger.id }}"}}]},
              {"if":[{"condition":"template","value_template":"{{ antwort == '' and is_state(sensor,'on') }}"}],
               "then":[{"variables":{"antwort":"Bewegung"}}]},
              {"if":[{"condition":"template","value_template":"{{ antwort == '' and state_attr(echo,'last_called_timestamp') != ts0 }}"}],
               "then":[{"variables":{"antwort":"Sprachbefehl am Echo"}}]}],
             "until":[{"condition":"template","value_template":"{{ antwort != '' or now().timestamp() - t0 >= 120 or (lights | select('is_state','on') | list | count == 0) }}"}]}},
          {"if":[{"condition":"template","value_template":"{{ antwort != '' }}"}],
           "then":[log("Antwort erhalten ({{ antwort }}) – Licht bleibt an"),
                   {"if":[{"condition":"template","value_template":"{{ antwort == \"Alexa 'Ich bin noch da'\" }}"}],
                    "then":[{"delay":{"seconds":3}},{"action":notify,"data":{"message":"Okay, das Licht bleibt an.","data":{"type":"tts"}},"continue_on_error":True}]}],
           "else":[
             {"if":[alle_aus],"then":[log("Licht wurde von Hand ausgeschaltet"),{"stop":"Licht von Hand aus"}]},
             log("Keine Antwort – Licht aus"),
             {"action":"light.turn_off","target":{"entity_id":lights}},
             {"wait_for_trigger":[motion_on],"timeout":{"minutes":2},"continue_on_timeout":True},
             {"if":[{"condition":"template","value_template":"{{ wait.trigger is none }}"}],
              "then":[{"stop":"Raum leer – Licht aus"}],
              "else":[{"action":"light.turn_on","target":{"entity_id":lights}}]}]}]}]}}],
     "mode":"single","max_exceeded":"silent"}
K=build("1795982964966","Küchenlicht bei Belegung","in der Küche",
  ["light.kuche_arbeitslicht","light.kuche_strahler_1","light.kuche_strahler_2","light.kuche_strahler_3","light.kuche_strahler_4"],
  "binary_sensor.kuche_bewegungsmelder_belegung","sensor.kuche_bewegungsmelder_beleuchtungsstarke","input_number.lux_schwelle_kuche",
  "media_player.kuche_echo_dot","notify.alexa_media_kuche_echo_dot",5)
B=build("1796026757619","Badlicht an bei Belegung","im Bad",["light.bad_badlicht"],
  "binary_sensor.bad_bewegungsmelder_belegung","sensor.bad_bewegungsmelder_beleuchtungsstarke","input_number.lux_schwelle_bad",
  "media_player.bad_echo_dot","notify.alexa_media_bad_echo_dot",5)
d=sys.argv[1]
json.dump(K,open(d+'/kuechenlicht_bei_belegung.json','w'),indent=1,ensure_ascii=False)
json.dump(B,open(d+'/badlicht_bei_belegung.json','w'),indent=1,ensure_ascii=False)
