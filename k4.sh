#!/bin/bash
# Google proje kotasi doldugu icin Pati'nin Firebase kaydi, robotun projesinde (dsco-yayin-robotu) acilir.
P=dsco-yayin-robotu; SA=play-yayin; F=https://firebase.googleapis.com/v1beta1; HESAP=421649591; PK=com.dsco.pativapuru
api(){ curl -s -X "$1" -H "Authorization: Bearer $(gcloud auth print-access-token)" -H "x-goog-user-project: $P" -H 'Content-Type: application/json' ${3:+-d "$3"} "$F/$2"; }
k(){ tr -d '\n' | cut -c1-170; echo; }
gcloud config set project $P --quiet 2>/dev/null
for i in 1 2 3 4 5 6; do api POST "projects/$P:addFirebase" '{}' >/tmp/a; grep -q '"error"' /tmp/a || break; grep -q ALREADY_EXISTS /tmp/a && break; sleep 10; done; k </tmp/a
for i in $(seq 1 20); do api GET "projects/$P" | grep -q '"state": "ACTIVE"' && { echo ACIK; break; }; sleep 4; done
api POST "projects/$P:addGoogleAnalytics" "{\"analyticsAccountId\":\"$HESAP\"}" | k; sleep 15
api POST "projects/$P/iosApps" "{\"displayName\":\"Pati Vapuru iOS\",\"bundleId\":\"$PK\",\"appStoreId\":\"6850791064\"}" | k
api POST "projects/$P/androidApps" "{\"displayName\":\"Pati Vapuru Android\",\"packageName\":\"$PK\"}" | k
gcloud projects add-iam-policy-binding $P --member="serviceAccount:$SA@$P.iam.gserviceaccount.com" --role=roles/firebase.viewer --condition=None --quiet >/dev/null && echo OKUMA_TAMAM
sleep 12
for ID in dsco-lokum-ustasi dsco-ucte-uc dsco-vizir $P; do echo "$ID ios=$(api GET projects/$ID/iosApps | grep -c '"appId"') android=$(api GET projects/$ID/androidApps | grep -c '"appId"') ga=$(api GET projects/$ID/analyticsDetails | grep -c analyticsAccountId)"; done
echo "=== BITTI ==="
