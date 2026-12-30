// tools/build/play.py: the save a development run starts from, completed as the desktop app completes a player's first one
// (every fighter there, no first-run screens). args: a folder with no settings, the run's data folder.
System.Console.WriteLine(OpenSmash.Core.CompleteSave.CompleteFirst(args[0], args[1]));
