display dialog "Remove Susato and her saved settings from this Mac?" with title "Uninstall Susato" buttons {"Cancel", "Remove"} default button "Cancel" cancel button "Cancel" with icon caution
set outcome to do shell script "/bin/sh " & quoted form of (POSIX path of (path to resource "uninstall_mac.sh"))
if outcome is "removed" then
	display dialog "Susato has been removed." with title "Uninstall Susato" buttons {"OK"} default button "OK"
else
	display dialog "Susato is not in your Applications folder." with title "Uninstall Susato" buttons {"OK"} default button "OK"
end if
