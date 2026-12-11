import 'package:flutter/material.dart';
import 'core/local_accounts.dart';
import 'core/cloud.dart';
import 'core/notifications.dart';
import 'features/auth/auth_screens.dart';
import 'features/home/home_screen.dart';

class AuthGate extends StatefulWidget {
  const AuthGate({super.key});

  @override
  State<AuthGate> createState() => _AuthGateState();
}

class _AuthGateState extends State<AuthGate> {
  late Future<bool> _check;

  @override
  void initState() {
    super.initState();
    _check = LocalAccounts.instance.hasSession().then((ok) async {
      if (ok) await LocalAccounts.migrateLegacy();
      return ok;
    });
    Cloud.instance.sync();
    Notifier.instance.reschedule();
  }

  void refresh() => setState(() => _check = LocalAccounts.instance.hasSession());

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<bool>(
      future: _check,
      builder: (context, snapshot) {
        if (snapshot.connectionState != ConnectionState.done) {
          return const Scaffold(body: Center(child: CircularProgressIndicator()));
        }
        if (snapshot.data == true) return HomeScreen(onLogout: refresh);
        return LoginScreen(onAuthenticated: refresh);
      },
    );
  }
}
